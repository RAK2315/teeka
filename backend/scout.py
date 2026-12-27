"""New scams going round, from official Indian warnings only.

A Sarvam Managed Agent (the system behind Cowork) searches government sites and answers as JSON. It runs at most once a
day, and code checks every item before anyone sees it. The model finds and summarises; it never gives advice, and an
item without an official page is dropped.
"""

import asyncio
import json
import re
import time
import uuid
from datetime import date
from pathlib import Path
from urllib.parse import urlparse

import httpx
from loguru import logger

import config

BASE = "https://chat.sarvamclaw.sarvam.ai"
SITES = ["pib.gov.in", "cybercrime.gov.in", "i4c.mha.gov.in", "mha.gov.in", "rbi.org.in", "npci.org.in", "sancharsaathi.gov.in", "dot.gov.in", "trai.gov.in", "uidai.gov.in", "cert-in.org.in", "incometax.gov.in"]
SAVED = Path(__file__).parent / "scenarios" / "scams_now.json"  # the last good run, so the page is never empty
DAY = 24 * 3600
DRILLS = ("digital_arrest", "bank_kyc", "family_emergency", "investment", "wrong_payment", "power_cut")

INSTRUCTIONS = (
    "You keep a short list of phone, message and online scams that Indian government bodies are warning the public about now. "
    "Search the web, prefer the most recent warnings, and open the page before you use it. "
    "Return three or four different scams. For each one: a name of at most six plain words; how it works in one or two short "
    "sentences an elderly person would understand; the one thing that gives it away, in one sentence; the exact address and "
    "title of the official page you read; that page's date as YYYY-MM-DD, or an empty string if it shows none; and which practice "
    "call is closest: digital_arrest (fake police or officials), bank_kyc (fake bank or a request for a code), "
    "family_emergency (someone posing as a relative), investment (a promise of easy profit), wrong_payment (money sent by mistake), "
    "power_cut (a connection that will be cut off), or none. "
    "Use only what the page says. Never include phone numbers, links or payment details in the text, never name a victim, and "
    "leave a scam out if you did not read an official page about it."
)
_text = {"type": "string", "maxLength": 320}
SCHEMA = {
    "type": "object", "additionalProperties": False, "required": ["scams"],
    "properties": {"scams": {"type": "array", "maxItems": 4, "items": {
        "type": "object", "additionalProperties": False, "required": ["name", "how", "giveaway", "url", "title", "date", "drill"],
        "properties": {"name": {"type": "string", "maxLength": 60}, "how": _text, "giveaway": _text, "url": {"type": "string"},
                       "title": {"type": "string", "maxLength": 200}, "date": {"type": "string"}, "drill": {"type": "string", "enum": [*DRILLS, "none"]}}}}},
}
SETTINGS = {
    "version": 1, "temperature": 0.2, "output_schema": SCHEMA, "limits": {"max_turns": 14, "max_tool_calls_per_turn": 16},
    "builtin_tools": {"web_search": {"allowed_domains": SITES}, "sandbox": False, "code_mode": False, "todo": False, "schedules": False, "clarify": False, "subagents": False},
}


def client() -> httpx.AsyncClient:
    return httpx.AsyncClient(base_url=BASE, timeout=40, headers={"Authorization": f"Bearer {config.api_key()}", "X-Panja-Origin": "managed_agents"})


async def call(http: httpx.AsyncClient, method: str, path: str, body: dict | None = None) -> dict:
    r = await http.request(method, path, json=body)
    if r.is_error:
        raise RuntimeError(f"{method} {path.split('/')[2]} returned {r.status_code}: {r.text[:300]}")
    return r.json() if r.content else {}


def official(url: str) -> bool:
    parts = urlparse(url)
    host = (parts.hostname or "").lower()
    return parts.scheme == "https" and any(host == s or host.endswith("." + s) for s in SITES)


def clean(found: list[dict]) -> list[dict]:
    """Drop anything without an official page, or whose text carries a number, a link or an address."""
    out = []
    for item in found:
        text = " ".join(str(item.get(k, "")) for k in ("name", "how", "giveaway"))
        if not official(str(item.get("url", ""))) or re.search(r"https?:|www\.|@|\d{5,}", text) or not all(item.get(k) for k in ("name", "how", "giveaway")):
            continue
        day = item.get("date") or ""
        out.append({**{k: str(item[k]).strip() for k in ("name", "how", "giveaway", "url")}, "title": str(item.get("title") or "")[:200],
                    "date": day if re.fullmatch(r"\d{4}-\d\d-\d\d", day) and day <= date.today().isoformat() else "",
                    "drill": item["drill"] if item.get("drill") in DRILLS else None})
    return out


async def search(agent: str) -> list[dict]:
    """One run of the agent."""
    async with client() as http:
        session = (await call(http, "POST", "/v1/conversations", {"agentId": agent}))["id"]
        turn = (await call(http, "POST", "/v1/responses", {"id": session, "stream": False, "message": {
            "id": str(uuid.uuid4()), "role": "user", "parts": [{"type": "text", "text": f"Today is {date.today():%d %B %Y}. Update the list."}]}}))["responseId"]
        path = f"/v1/conversations/{session}/responses/{turn}"
        for _ in range(100):
            await asyncio.sleep(3)
            status = (await call(http, "GET", f"{path}/status")).get("status")
            if status != "in_progress":
                break
        if status != "completed":
            raise RuntimeError(f"the run ended as {status}")
        return clean(((await call(http, "GET", path)).get("structuredOutput") or {}).get("scams", []))


_now: dict = json.loads(SAVED.read_text(encoding="utf-8")) if SAVED.exists() else {"checked": 0, "scams": []}
_words: dict[tuple, str] = {}
_running: asyncio.Task | None = None


async def _refresh():
    global _now
    try:
        found = await search(config.scout_agent())
        if len(found) >= 2:
            _now = {"checked": time.time(), "scams": found}
            _words.clear()
            return logger.info(f"scam watch: {len(found)} official warnings")
        logger.warning("scam watch: too few usable warnings, keeping the last list")
    except Exception as e:
        logger.warning(f"scam watch failed, keeping the last list: {type(e).__name__}: {e}")
    _now = {**_now, "tried": time.time()}


async def latest(language: str, rest) -> dict:
    """The list in the person's language. An old list starts a new search, but nobody waits for it."""
    global _running
    due = time.time() - max(_now["checked"], _now.get("tried", 0)) > DAY
    if due and not config.is_mock() and config.scout_agent() and (_running is None or _running.done()):
        _running = asyncio.create_task(_refresh())
    now = _now

    async def say(text: str) -> str:
        key = (language, text)
        if key not in _words:
            _words[key] = await rest.translate(text, "en-IN", language)
        return _words[key]

    async def one(item: dict) -> dict:
        en = {k: item[k] for k in ("name", "how", "giveaway")}
        if language == "en-IN":
            return item
        try:
            here = dict(zip(en, await asyncio.gather(*(say(t) for t in en.values()))))
        except Exception as e:
            logger.warning(f"scam watch translation failed: {type(e).__name__}")
            here = en
        return {**item, **here}

    return {"checked": now["checked"], "scams": list(await asyncio.gather(*(one(i) for i in now["scams"])))}

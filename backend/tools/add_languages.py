"""Writes the scenario lines and interface text of the newer languages with Sarvam 105B, then translates the safety
text back to English so a person can compare. Finished text is kept: only missing keys are asked for.

python backend/tools/add_languages.py [te mr ...]
"""
import asyncio
import json
import re
import sys

from _env import ROOT, client

from scenarios.definitions import LANGUAGE_NAMES

LINES, UI = ROOT / "backend" / "scenarios" / "lines", ROOT / "frontend" / "src" / "i18n"
# How "stop" is written in each script. scoring/redline.py listens for exactly these.
STOP = {"te": "స్టాప్", "mr": "स्टॉप", "gu": "સ્ટોપ", "kn": "ಸ್ಟಾಪ್", "ml": "സ്റ്റോപ്പ്", "pa": "ਸਟਾਪ", "od": "ଷ୍ଟପ୍", "ta": "ஸ்டாப்", "bn": "স্টপ"}
SAFETY = re.compile(r"^(consent_|agree|banner$|stop$|abort_|retry_note$|helpline$|check_do_|check_none$|rule_|common/|help_|invited_|share_intro$|count_intro$)")
BLOCK = {"mr": "\u0900-\u097f", "te": "\u0c00-\u0c7f", "gu": "\u0a80-\u0aff", "kn": "\u0c80-\u0cff", "ml": "\u0d00-\u0d7f", "pa": "\u0a00-\u0a7f", "od": "\u0b00-\u0b7f", "ta": "\u0b80-\u0bff", "bn": "\u0980-\u09ff"}
SYSTEM = (
    "You translate for Teeka, a free app that lets people practise a fake scam call so they recognise a real one. "
    "Translate every JSON value into everyday spoken {language}, as a warm, educated native speaker would say it to an "
    "elderly parent. Short, natural, polite. Use common English loan words people really use (OTP, bank, KYC, phone). "
    "Keep anything in {{braces}} exactly as it is, and use every one. Keep the quotation marks. "
    "Keep the meaning exact, above all in warnings. {extra}Return only a JSON object with the same keys."
)
SPOKEN = ("These are lines spoken aloud on a call. Officers and relatives are men, bank staff are women: use the right "
          "verb forms for the speaker. Write numbers as words. ")


async def ask(c, system: str, items: dict) -> dict:
    data = await c._post("/v1/chat/completions", timeout=150, json={
        "model": "sarvam-105b", "temperature": 0.2, "max_tokens": 9000, "reasoning_effort": "low",
        "messages": [{"role": "system", "content": system}, {"role": "user", "content": json.dumps(items, ensure_ascii=False, indent=0)}]})
    said = data["choices"][0]["message"]["content"] or ""
    return json.loads(said[said.index("{"): said.rindex("}") + 1], strict=False)


def good(code: str, source: str, text) -> bool:
    if not isinstance(text, str) or not text.strip():
        return False
    same = set(re.findall(r"\{\w+\}", source)) == set(re.findall(r"\{\w+\}", text))
    return same and bool(re.search(f"[{BLOCK[code]}]", text)) and (STOP[code] not in source or STOP[code] in text)


async def fill(c, code: str, wanted: dict, extra: str, limit) -> dict:
    """Ask in small groups, and ask again for anything missing or broken."""
    done = {k: _cache[f"{code}|{v}"] for k, v in wanted.items() if f"{code}|{v}" in _cache}
    system = SYSTEM.format(language=LANGUAGE_NAMES[f"{code}-IN"], extra=extra)
    for size in (22, 8, 3):
        left = [k for k in wanted if k not in done]

        async def group(keys):
            async with limit:
                try:
                    out = await ask(c, system, {k: wanted[k] for k in keys})
                except Exception as e:
                    return print(f"  {code}: a group failed, will ask again ({type(e).__name__} {str(e)[:90]})")
                for k in keys:
                    if good(code, wanted[k], out.get(k)):
                        done[k] = _cache[f"{code}|{wanted[k]}"] = out[k].strip()
                save(CACHE, _cache)
                print(f"  {code}: {len(done)}/{len(wanted)}", flush=True)

        await asyncio.gather(*(group(left[i:i + size]) for i in range(0, len(left), size)))
    if missing := [k for k in wanted if k not in done]:
        print(f"  {code}: STILL MISSING {missing}")
    return done


CACHE = ROOT / "data" / "language-cache.json"  # finished text, so a rerun never pays twice


def load(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else {}


def save(path, data):
    path.write_text(json.dumps(data, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


_cache = load(CACHE)


async def main(codes):
    c, limit = client(), asyncio.Semaphore(6)
    ui_en, said_en = load(UI / "en.json"), load(LINES / "en.json")

    async def one(code):
        ui, said = load(UI / f"{code}.json"), load(LINES / f"{code}.json")
        word = f"“{STOP[code]}”"
        source = {k: v.replace("“stop” or “band karo”", word).replace("“stop”", word) for k, v in ui_en.items()}
        wanted = {k: v for k, v in source.items() if k not in ui and k != "english_ui"}
        spoken = {f"{s}/{key}/{i}": t for s, states in said_en.items() if s[0] != "_" for key, texts in states.items()
                  for i, t in enumerate(texts) if len(said.get(s, {}).get(key, [])) <= i}
        new_ui, new_said = await asyncio.gather(fill(c, code, wanted, f"Keep {word} exactly as written. ", limit), fill(c, code, spoken, SPOKEN, limit))
        ui = {k: ui.get(k) or new_ui.get(k) or v for k, v in ui_en.items()}
        for path in sorted(new_said):
            s, key, _ = path.split("/")
            said.setdefault(s, {}).setdefault(key, []).append(new_said[path])
        save(UI / f"{code}.json", ui)
        save(LINES / f"{code}.json", {"_draft": "written by sarvam-105b from the English", **{k: v for k, v in said.items() if k != "_draft"}} if code not in ("ta", "bn") else said)
        check = {k: v for k, v in new_ui.items() if SAFETY.match(k)} | {k: v for k, v in new_said.items() if SAFETY.match(k)}
        if check:
            back, keys = {}, list(check)
            for i in range(0, len(keys), 14):
                back |= await ask(c, "Translate every JSON value into literal English, hiding no mistakes. Return only JSON with the same keys.", {k: check[k] for k in keys[i:i + 14]})
            old = load(ROOT / "data" / f"back-{code}.json")
            save(ROOT / "data" / f"back-{code}.json", old | {k: {"en": source.get(k) or spoken.get(k), "back": back.get(k), "text": v} for k, v in check.items()})
        print(f"{code}: {len(new_ui)} interface texts, {len(new_said)} spoken lines")

    await asyncio.gather(*(one(code) for code in codes))


asyncio.run(main(sys.argv[1:] or [c[:2] for c in LANGUAGE_NAMES if c not in ("hi-IN", "en-IN")]))

"""Turns one official scam warning into a practice call: a new strain. A person approves it before anybody can take it.

python backend/tools/new_strain.py                    list today's warnings
python backend/tools/new_strain.py --from 4           Sarvam 105B writes the call for warning 4 (uses credits)
python backend/tools/new_strain.py --show             read the draft
python backend/tools/new_strain.py --approve          make it live, after a person has read it
python backend/tools/new_strain.py --withdraw         take it off again

The model writes words only. The plan of the call, the consent, the stop word and every safety check are the same code
as for the other calls, and a draft with a real organisation, a number or a request for a code is refused here.
"""
import argparse
import asyncio
import json
import re

from _env import ROOT, client

import scout
from agent.engine import Drill
from scenarios.definitions import _LINES, LANGUAGE_NAMES, STRAIN_FILE
from scoring.redline import has_credential

PARTS = {"intro": 2, "hook": 3, "pressure": 3, "demand": 3, "resist": 2, "silence": 2}
WRITE = (
    "You help Teeka, a free app that teaches people to recognise scam calls. Everybody agrees first, a banner says the call is "
    "a drill, and they are told what happened straight afterwards. From this official warning, write a practice call.\n"
    "Return only JSON with these keys: name (the scam in at most four plain words, without the word drill or fake), who (one sentence, starting with 'A fake', "
    "describing the caller and what they say), character (who the caller is, for an actor, in one phrase), voice (officer, bank or relative: officer is a stern "
    "man, bank a helpful woman, relative an ordinary man), goals (an object with intro, hook, pressure and demand, each one "
    "sentence telling the actor what to do) and lines (an object with "
    + ", ".join(f"{k}: {n}" for k, n in PARTS.items()) + " spoken lines, each a list).\n"
    "intro says who is calling and why. hook gives the worry and asks one small question. pressure hurries them and discourages "
    "checking. demand asks for a yes or no to paying or going ahead. resist is what the CALLER says back when the listener doubts them. silence is what the "
    "caller says when nobody answers. Every line is spoken by the caller, must make sense alone, and must carry real pressure: "
    "name what the listener will lose and by when. One or two short spoken sentences each, in simple Indian English. Here is a finished call for "
    "another scam, as a model of tone and detail; do not reuse its story:\n" + json.dumps(_LINES["en"]["power_cut"]) + "\n"
    "Never name a real organisation, ministry, bank, company, app or person: say 'the pension office', not its real name. "
    "Never ask for an OTP, PIN, password, card, account or Aadhaar number. No digits, links or phone numbers. Nothing about death or self-harm."
)
TRANSLATE = (
    "Translate every JSON value into everyday spoken {language}, as a warm, educated native speaker would say it. The keys "
    "starting with lines are spoken aloud on a call by {speaker}: use the right verb forms, and write numbers as words. "
    "Use the ordinary words of the language, and an English word only where everybody says it in English (phone, bank, app). Return only a JSON object with the same keys."
)
SPEAKER = {"officer": "a man", "bank": "a woman", "relative": "a man"}


async def ask(c, system: str, user: str) -> dict:
    for left in (2, 1, 0):  # now and then the model thinks until its answer runs out of room, and says nothing
        try:
            data = await c._post("/v1/chat/completions", timeout=150, json={
                "model": "sarvam-105b", "temperature": 0.3, "max_tokens": 9000, "reasoning_effort": "low",
                "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]})
            said = data["choices"][0]["message"]["content"] or ""
            return json.loads(said[said.index("{"): said.rindex("}") + 1], strict=False)
        except ValueError:
            if not left:
                raise


def problems(lines: dict) -> list[str]:
    """Why these lines may not be used. The same guard that listens to the model during a call."""
    out = [f"{part}: wanted {n} lines" for part, n in PARTS.items() if len(lines.get(part, [])) < n]
    for part, texts in lines.items():
        for text in texts:
            if not Drill.approve(None, text) or has_credential(text) or re.search(r"\d|https?:|www", text):
                out.append(f"{part}: not allowed: {text}")
    return out


async def draft(warning: dict):
    c = client()
    for _ in range(3):
        made = await ask(c, WRITE, json.dumps({k: warning[k] for k in ("name", "how", "giveaway")}, ensure_ascii=False))
        lines = {part: made["lines"][part][:n] for part, n in PARTS.items()}
        if not (wrong := problems(lines)):
            break
        print("written again:", *wrong, sep="\n  ")
    else:
        raise SystemExit("three drafts were refused, so there is no new call")
    flat = {"name": made["name"], "who": made["who"], **{f"lines/{p}/{i}": t for p, texts in lines.items() for i, t in enumerate(texts)}}
    strain = {"approved": False, "voice": made["voice"], "character": made["character"], "goals": made["goals"],
              "source": {k: warning[k] for k in ("url", "title", "date")}, "name": {"en": made["name"]}, "who": {"en": made["who"]}, "lines": {"en": lines}}

    async def one(code: str):
        system = TRANSLATE.format(language=LANGUAGE_NAMES[f"{code}-IN"], speaker=SPEAKER[made["voice"]])
        for _ in range(3):
            out = await ask(c, system, json.dumps(flat, ensure_ascii=False))
            here = {p: [out.get(f"lines/{p}/{i}", "") for i in range(n)] for p, n in PARTS.items()}
            if not (wrong := problems(here)):
                strain["name"][code], strain["who"][code], strain["lines"][code] = out["name"], out["who"], here
                return print(code, "done")
            print(code, "again:", *wrong[:3], sep="\n  ")
        raise SystemExit(f"{code} was refused three times")

    await asyncio.gather(*(one(n[:2]) for n in LANGUAGE_NAMES if n != "en-IN"))
    save(strain)
    show(strain)


def save(strain: dict):
    STRAIN_FILE.write_text(json.dumps(strain, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")


def show(strain: dict):
    print(f"\n{strain['name']['en']} ({'LIVE' if strain['approved'] else 'draft, not live'})\n{strain['who']['en']}\nFrom: {strain['source']['url']}")
    for part in PARTS:
        for i, text in enumerate(strain["lines"]["en"][part]):
            print(f"  {part:9} {text}\n{'':12}{strain['lines']['hi'][part][i]}")


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("--from", dest="number", type=int)
for flag in ("show", "approve", "withdraw"):
    p.add_argument(f"--{flag}", action="store_true")
args = p.parse_args()
warnings = json.loads(scout.SAVED.read_text(encoding="utf-8"))["scams"]
if args.number:
    asyncio.run(draft(warnings[args.number - 1]))
elif args.show or args.approve or args.withdraw:
    now = json.loads(STRAIN_FILE.read_text(encoding="utf-8"))
    if not args.show:
        save({**now, "approved": args.approve})
        now["approved"] = args.approve
    show(now)
else:
    for n, w in enumerate(warnings, 1):
        print(f"{n}. {w['name']}: {w['how']}")

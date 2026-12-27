"""Phase 10: replace the Tamil and Bengali drafts with Sarvam translations.

Scenario lines are translated from Hindi, interface text from English. Then regenerates
docs/native-check.md, the consent and safety text a native speaker should read.
Finished translations are cached in data/translate-cache.json, so a rerun never pays twice.
"""
import asyncio
import json
import re
import sys

from _env import ROOT, client

from sarvam_rest import SarvamError
from scenarios.definitions import LANGUAGE_NAMES

LINES = ROOT / "backend" / "scenarios" / "lines"
UI = ROOT / "frontend" / "src" / "i18n"
# Kept as they are: a switch label that must stay readable in English.
KEEP = {"english_ui"}
# Safety text the translation got wrong, so the hand-written line stays. In consent_stop it told
# people to say a Bengali word the drill does not listen for; the others changed the meaning.
OURS_UI = {"consent_stop", "retry_note", "isolation_note", "abort_distress", "choose"}
OURS_SPOKEN = {"reveal", "reveal_police", "reveal_resisted", "abort_distress"}


def native_check():
    en, out = json.loads((UI / "en.json").read_text(encoding="utf-8")), ["# Consent and safety text to check\n"]
    out.append("Please check that each line is natural, polite, and means the same as the English.\n")
    keys = [k for k in en if k.startswith("consent_") or k.startswith(("check_", "sign_", "retry", "invited_")) or k in ("agree", "agree_type", "banner", "stop", "abort_credential", "abort_distress", "isolation_note", "helpline", "sms_practice", "sms_text", "invite_message", "share_intro", "count_intro")]
    spoken = json.loads((LINES / "en.json").read_text(encoding="utf-8"))["common"]
    for code, name in {c[:2]: n.split(" ")[0] for c, n in LANGUAGE_NAMES.items() if c not in ("hi-IN", "en-IN")}.items():
        ui, said = (json.loads((folder / f"{code}.json").read_text(encoding="utf-8")) for folder in (UI, LINES))
        out += [f"\n## {name}\n", "| English | " + name + " |", "|---|---|"]
        out += [f"| {en[k]} | {ui[k]} |" for k in keys]
        out += [f"| (spoken) {spoken[k][0]} | {said['common'][k][0]} |" for k in spoken]
    (ROOT / "docs" / "native-check.md").write_text("\n".join(out) + "\n", encoding="utf-8")


async def main():
    if "--check-only" not in sys.argv:
        c, limit = client(), asyncio.Semaphore(4)

        saved = ROOT / "data" / "translate-cache.json"
        cache = json.loads(saved.read_text(encoding="utf-8")) if saved.exists() else {}

        async def tr(text, source, target):
            key = f"{target}|{text}"
            async with limit:
                for wait in (5, 10, 20, 40, 60, None):
                    if key in cache:
                        break
                    try:
                        cache[key] = await c.translate(text, source, target)
                        saved.write_text(json.dumps(cache, ensure_ascii=False, indent=1), encoding="utf-8")
                    except SarvamError as e:
                        if "429" not in str(e) or wait is None:
                            raise
                        await asyncio.sleep(wait)
            return cache[key]

        hi = json.loads((LINES / "hi.json").read_text(encoding="utf-8"))
        en = json.loads((UI / "en.json").read_text(encoding="utf-8"))
        for code in ("ta", "bn"):
            target = f"{code}-IN"
            said = {"_draft": "translated with sarvam-translate:v1"}
            for scenario, states in hi.items():
                said[scenario] = {k: list(await asyncio.gather(*(tr(t, "hi-IN", target) for t in v))) for k, v in states.items()}
            before = json.loads((LINES / f"{code}.json").read_text(encoding="utf-8"))
            said["common"] |= {k: before["common"][k] for k in OURS_SPOKEN}
            ours = json.loads((UI / f"{code}.json").read_text(encoding="utf-8"))
            texts = await asyncio.gather(*(tr(v, "en-IN", target) for k, v in en.items() if k not in KEEP | OURS_UI))
            ui = dict(zip((k for k in en if k not in KEEP | OURS_UI), texts))
            ui = {k: ours[k] if k in OURS_UI else ui.get(k, en[k]) for k in en}
            for k, v in en.items():
                if set(re.findall(r"\{\w+\}", v)) != set(re.findall(r"\{\w+\}", ui[k])):
                    print(f"{code}: kept the old text for {k}, the translation lost a placeholder")
                    ui[k] = json.loads((UI / f"{code}.json").read_text(encoding="utf-8"))[k]
            (LINES / f"{code}.json").write_text(json.dumps(said, ensure_ascii=False, indent=1), encoding="utf-8")
            (UI / f"{code}.json").write_text(json.dumps(ui, ensure_ascii=False, indent=1), encoding="utf-8")
            print(f"{code}: done")
    native_check()
    print("wrote docs/native-check.md")


asyncio.run(main())

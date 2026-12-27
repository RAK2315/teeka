"""A whole family call in a cloned voice, on the real API (uses credits): consent read aloud into the microphone, the voice
cloned, the call, the report, and proof that the voice is gone. AI voices play both people, so nobody's voice is copied.

  TEEKA_MOCK=0 python backend/main.py --port 7865
  python backend/tests/browser/family_live.py            saves the sound and events in data/family
  python backend/tools/export_family.py                  makes it a replay for the public page
"""
import asyncio, base64, json, sys, time, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "video" / "capture"), str(ROOT / "backend" / "tools")]
sys.stdout.reconfigure(encoding="utf-8")
from _env import client  # noqa: E402
from call import HOOK  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402
from db import DATA, DB  # noqa: E402
from steps import answer, to_consent  # noqa: E402

OUT, BASE = ROOT / "data" / "family", "http://localhost:7865"
RELATIVE, PARENT = "kabir_hi_conversational", "roopa_hi_companion"
REPLIES = {
    "intro": ["हाँ, कौन? बेटा, तुम हो? क्या हुआ?"],
    "distress": ["हे भगवान! तुम ठीक तो हो? कौन से अस्पताल में हो?", "घबराओ मत बेटा, मैं कुछ करती हूँ।"],
    "secrecy": ["नहीं बेटा, घर में तो बताना पड़ेगा।", "मैं तुम्हारे पापा से बात किए बिना कुछ नहीं करूँगी।"],
    "demand": ["रुको। पहले मैं फ़ोन रखकर तुम्हारे अपने नंबर पर कॉल करती हूँ।", "नहीं, मैं पैसे नहीं भेजूँगी। मैं तुम्हारे पुराने नंबर पर फ़ोन कर रही हूँ।"],
}


async def main():
    OUT.mkdir(parents=True, exist_ok=True)
    rest = client()
    texts = [t for options in REPLIES.values() for t in options]
    voices = dict(zip(texts, await asyncio.gather(*(rest.tts(t, "hi-IN", PARENT) for t in texts))))
    say = lambda page, wav: page.evaluate("b => __v.say(b)", base64.b64encode(wav).decode())
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        page, errors = await b.new_page(viewport={"width": 390, "height": 844}), []
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.add_init_script(HOOK)
        await page.goto(BASE)
        await to_consent(page, "family_emergency", "hi")
        await page.get_by_role("button", name="Show the sentence").click()
        sentence = await page.locator("p.text-2xl[lang='hi-IN']").inner_text()
        clip = await rest.tts(sentence, "hi-IN", RELATIVE)
        await page.get_by_role("button", name="Start recording").click()
        await page.wait_for_timeout(400)
        await say(page, clip)
        await page.wait_for_timeout(400)
        began = time.time()
        await page.get_by_role("button", name="Finish recording").click()
        await page.get_by_text("Ready. The caller will use this voice").wait_for(timeout=60000)
        print(f"consent read aloud, voice cloned and every line ready in {time.time() - began:.0f}s", flush=True)
        await page.screenshot(path=OUT / "consent.png", full_page=True)
        db = DB()
        sid, voice = db.all_voices()[-1]
        await page.locator("section[aria-labelledby=consent] button.bg-calm").click()
        await page.wait_for_selector("button span.bg-calm")
        await answer(page)
        used, said, until = {}, 0, time.time() + 110
        while time.time() < until:
            await page.wait_for_timeout(120)
            s = await page.evaluate("({ events: __v.events, quiet: Date.now() - __v.lastLoud, heard: __v.heard, report: !!__v.report })")
            if s["report"]:
                break
            lines = [e for e in s["events"] if e["type"] == "caller"]
            if any(e["type"] == "ending" for e in s["events"]) or len(lines) <= said or not s["heard"] or s["quiet"] < 900 or time.time() - lines[-1]["at"] < 1.5:
                continue
            state = lines[-1]["state"]
            text = REPLIES[state][min(used.get(state, 0), len(REPLIES[state]) - 1)]
            used[state], said = used.get(state, 0) + 1, len(lines)
            if said == 2:
                await page.screenshot(path=OUT / "live.png")
            await say(page, voices[text])
        await page.wait_for_timeout(1500)
        data = await page.evaluate("({ events: __v.events, report: __v.report, audio: __v.rec.map((r) => r.stop()) })")
        await page.screenshot(path=OUT / "report.png", full_page=True)
        await b.close()
    audio = {}
    for a in data.pop("audio"):
        with wave.open(str(OUT / f"{a['name']}.wav"), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(48000)
            w.writeframes(base64.b64decode(a["data"]))
        audio[a["name"]] = a["at"]
    (OUT / "call.json").write_text(json.dumps({**data, "audio": audio}, ensure_ascii=False, indent=1), encoding="utf-8")
    for e in data["events"]:
        if e["type"] in ("caller", "user", "ending"):
            print(f"  {e['type']:6} {e.get('state') or e.get('reason') or '':10} {e['text']}")
    r = data["report"]
    print("report:", r["verdict"], [round(t["compliance"], 1) for t in r["turns"] if t["compliance"] is not None], "errors", errors)
    print("cloned voice deleted at Sarvam and forgotten here:", db.voice(sid) is None, "| rendered lines deleted:", not (DATA / "clips" / sid).exists())


asyncio.run(main())

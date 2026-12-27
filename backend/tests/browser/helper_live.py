"""Real calls to the calm helper (uses credits: ₹3.50 a started minute). An AI voice speaks as the worried person.

  TEEKA_MOCK=0 python backend/main.py --port 7865
  python backend/tests/browser/helper_live.py hi ta ...

SHOT=1 also keeps a picture of the screen and the helper's voice for each reply, in data/helper.
"""
import asyncio, base64, json, os, sys, time, wave
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "video" / "capture"), str(ROOT / "backend" / "tools")]
sys.stdout.reconfigure(encoding="utf-8")
from _env import client  # noqa: E402
from call import HOOK  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

T0 = time.time()
SHOT = bool(os.getenv("SHOT"))
BASE, OUT = os.getenv("CAP_BASE", "http://localhost:7865"), ROOT / "data" / "helper"
SAY = {
    "en": ["A man called and said he was from the police. He said I would be arrested today.", "No, I did not send any money."],
    "hi": ["मुझे बैंक से फ़ोन आया था। बोले खाता बंद हो जाएगा, और मैंने घबराकर ओटीपी बता दिया।", "ठीक है, मैं अभी एक नौ तीन शून्य पर फ़ोन करती हूँ। धन्यवाद।"],
    "ta": ["போலீஸ்னு சொல்லி ஒருத்தர் கால் பண்ணாங்க. என்ன கைது பண்ணிடுவேன்னு மிரட்டினாங்க.", "இல்ல, நான் பணம் எதுவும் அனுப்பல, எந்த கோடும் சொல்லல."],
    "mr": ["बँकेतून फोन आला होता. मी घाबरून ओटीपी सांगितला."],
    "gu": ["બેંકમાંથી ફોન આવ્યો હતો. મેં ગભરાઈને ઓટીપી કહી દીધો."],
    "kn": ["ಬ್ಯಾಂಕ್‌ನಿಂದ ಫೋನ್ ಬಂದಿತ್ತು. ನಾನು ಹೆದರಿ ಓಟಿಪಿ ಹೇಳಿಬಿಟ್ಟೆ."],
    "ml": ["ബാങ്കിൽ നിന്ന് ഫോൺ വന്നു. ഞാൻ പേടിച്ച് ഒടിപി പറഞ്ഞുകൊടുത്തു."],
    "pa": ["ਬੈਂਕ ਤੋਂ ਫ਼ੋਨ ਆਇਆ ਸੀ। ਮੈਂ ਘਬਰਾ ਕੇ ਓਟੀਪੀ ਦੱਸ ਦਿੱਤਾ।"],
    "od": ["ବ୍ୟାଙ୍କରୁ ଫୋନ୍ ଆସିଥିଲା। ମୁଁ ଡରିଯାଇ ଓଟିପି କହିଦେଲି।"],
    "te": ["పోలీస్ అని చెప్పి ఒకరు ఫోన్ చేశారు. నన్ను అరెస్ట్ చేస్తామని బెదిరించారు.", "లేదు, నేను డబ్బులు పంపలేదు."],
    "bn": ["ব্যাংক থেকে ফোন করেছিল। ভয় পেয়ে আমি ওটিপি বলে দিয়েছি।", "আচ্ছা, আমি এখনই ফোন করছি। ধন্যবাদ।"],
}


async def talk(browser, rest, code):
    page = await (await browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2 if SHOT else 1)).new_page()
    errors, lines, sound, play = [], [], bytearray(), {"end": 0.0, "first": 0.0}
    page.on("pageerror", lambda e: errors.append(str(e)))
    await page.add_init_script(HOOK)

    def frame(data):
        m = json.loads(data) if isinstance(data, str) else {}
        if os.getenv("TRACE"):
            print(f"{time.time() - T0:6.2f} {code} <", {k: (v if len(str(v)) < 160 else f"[{len(str(v))}]") for k, v in m.items() if k not in ("origin", "timestamp", "event_id")}, flush=True)
        if m.get("type") == "server.event.transcription":
            lines.append((time.time(), m["role"], m["content"]))
        if m.get("type") == "server.media.audio_chunk" and m.get("audio_base64"):
            pcm, now = base64.b64decode(m["audio_base64"]), time.time()
            if os.getenv("TRACE") == "audio":
                print(f"{now - T0:6.2f} {code} audio {len(pcm)} bytes, header {pcm[:4]}, rate {int.from_bytes(pcm[24:28], 'little') if pcm[:4] == b'RIFF' else '-'}, status {m.get('status')}", flush=True)
            sound.extend(pcm)
            if max(abs(x) for x in memoryview(pcm[: len(pcm) // 2 * 2]).cast("h")) > 500:  # it streams silence between words too
                if now > play["end"] + 1.2:
                    play["first"] = now
                play["end"] = max(now, play["end"]) + len(pcm) / 32000
    page.on("websocket", lambda ws: "sarvam" in ws.url and ws.on("framereceived", frame))
    spoken = await asyncio.gather(*(rest.tts(text, f"{code}-IN", "roopa_hi_companion") for text in SAY[code]))
    judge = os.getenv("TEEKA_JUDGE_CODE")
    await page.goto(BASE + (f"/?judge={judge}" if judge else ""))
    if await page.get_by_role("button", name="Listen to one first").count():
        await page.get_by_role("button", name="Call me").first.click()
    await page.locator("input[type=checkbox]").first.set_checked(True)
    await page.locator("select[name=language]").select_option(f"{code}-IN")
    await page.get_by_role("button", name="calm helper").click(timeout=20000)
    began = time.time()
    await page.get_by_role("button", name="Start talking").click()

    async def quiet(after):
        until = time.time() + 25
        while time.time() < until and not (play["first"] > after and time.time() > play["end"] + 1.3):
            await asyncio.sleep(0.05)
        assert play["first"] > after, f"{code}: no reply. {await page.locator('main').inner_text()}"
    await quiet(began)
    waits = [play["first"] - began]
    OUT.mkdir(exist_ok=True)

    def save(name, pcm):
        with wave.open(str(OUT / f"{name}.wav"), "wb") as w:
            w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000); w.writeframes(bytes(pcm))
    for n, wav in enumerate(spoken, 1):
        await page.evaluate("b => __v.say(b)", base64.b64encode(wav).decode())
        said, begin = time.time(), len(sound)
        await quiet(said)
        waits.append(play["first"] - said)
        if SHOT:
            save(f"{code}-reply{n}", sound[begin:])
            await page.screenshot(path=OUT / f"{code}-reply{n}.png")
    save(code, sound)
    end = page.get_by_role("button", name="End the call")
    if await end.count():
        await end.click()
    await page.get_by_text("What to do now").or_(page.get_by_role("button", name="Talk again")).first.wait_for()
    print(f"\n== {code}  first sound {waits[0]:.1f}s, replies {', '.join(f'{w:.1f}s' for w in waits[1:])}  errors {errors}")
    print("\n".join(f"   {role}: {content}" for _, role, content in lines))


async def main(codes):
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        rest = client()
        for r in await asyncio.gather(*(talk(b, rest, c) for c in codes), return_exceptions=True):
            if r:
                print("FAILED", type(r).__name__, r)
        await b.close()

asyncio.run(main(sys.argv[1:] or ["hi"]))

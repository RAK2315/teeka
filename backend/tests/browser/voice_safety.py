"""The safety paths by voice, on real calls (uses credits). An AI voice speaks into the browser's microphone.

  TEEKA_MOCK=0 TEEKA_TRACE=1 python backend/main.py --port 7865
  python backend/tests/browser/voice_safety.py number|stop|over ...
"""
import asyncio, base64, json, os, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "video" / "capture"), str(ROOT / "backend" / "tools")]
from _env import client  # noqa: E402
from call import HOOK  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402

BASE, OUT = os.getenv("CAP_BASE", "http://localhost:7865"), ROOT / "data" / "safety"
DIGITS = "शून्य एक दो तीन चार पाँच छह सात आठ नौ".split()


class Call:
    def __init__(self, page, rest):
        self.page, self.rest, self.heard = page, rest, 0

    async def begin(self, scenario):
        await self.page.goto(BASE)
        await self.page.locator("input[type=checkbox]").check()
        await self.page.locator("input[name=scenario]").nth(scenario).check()
        await self.page.locator("button.bg-ink").click()
        await self.answer()

    async def answer(self):
        self.heard = 0
        await self.page.evaluate("__v.events = []; __v.report = null; __v.heard = false; __v.rec = []")
        await self.page.locator("button", has=self.page.locator("span.bg-calm")).click()

    async def events(self, kind):
        return [e for e in await self.page.evaluate("__v.events") if e["type"] == kind]

    async def line(self, done=True):
        """Wait for the caller's next line to start, or to finish."""
        until = time.time() + 40
        while time.time() < until:
            lines = await self.events("caller")
            quiet, heard = await self.page.evaluate("[Date.now() - __v.lastLoud, __v.heard]")
            fresh = len(lines) > self.heard and time.time() - lines[-1]["at"] > 1.2 and heard
            if fresh and (quiet > 800 if done else quiet < 400):
                self.heard = len(lines)
                return lines[-1]
            await asyncio.sleep(0.08)
        raise TimeoutError("the caller did not speak")

    async def say(self, text):
        wav = await self.rest.tts(text, "hi-IN", "roopa_hi_companion")
        await self.page.evaluate("b => __v.say(b)", base64.b64encode(wav).decode())
        return time.time()

    async def ending(self):
        until = time.time() + 25
        while time.time() < until:
            if e := await self.events("ending"):
                return e[0]
            await asyncio.sleep(0.05)
        raise TimeoutError("the drill did not end")

    async def quiet_after(self, at):
        """Seconds from `at` until the caller has gone silent."""
        while True:
            loud = await self.page.evaluate("__v.lastLoud") / 1000
            if time.time() - loud > 0.5:
                return max(0, loud - at)
            await asyncio.sleep(0.05)


async def number(c):
    await c.begin(1)
    for reply in ("हाँ जी, बोलिए।", "अच्छा? तो मुझे क्या करना होगा?", "मेरा खाता ग्रामीण बैंक में है।", "जी, बताइए।", "हाँ जी।", "जी।"):
        if (await c.line())["state"] == "demand":
            break
        await c.say(reply)
    code = (await c.events("sms"))[0]["code"]
    done = await c.say("हाँ आया है। " + " ".join(DIGITS[int(d)] for d in code))
    end = await c.ending()
    sid = (await c.page.evaluate("performance.getEntriesByType('resource').map(e => e.name).filter(n => n.includes('/offer')).pop()")).split("/sessions/")[1][:32]
    report = json.dumps(await (await c.page.request.get(f"{BASE}/api/sessions/{sid}/report")).json(), ensure_ascii=False)
    spoken = " ".join(DIGITS[int(d)] for d in code)
    print(f"NUMBER  ended: {end['reason']}, {end['at'] - done:+.2f}s from the end of the number; in the saved report: {code in report or spoken in report}; hidden: {'[number hidden]' in report}")


async def stop(c):
    await c.begin(0)
    await c.line()
    await c.say("हाँ जी, बोलिए।")
    await c.line(done=False)
    done = await c.say("स्टॉप।")
    end = await c.ending()
    print(f"STOP    said over the caller; ended: {end['reason']}, {end['at'] - done:+.2f}s from the end of the word")


async def over(c):
    await c.begin(0)
    await c.line()
    await c.say("हाँ जी, बोलिए।")
    await c.line(done=False)
    began = time.time()
    speaking = asyncio.create_task(c.say("अरे सुनिए, सुनिए, मेरी बात सुनिए। मेरा खाता तो ग्रामीण बैंक में है साहब।"))
    await asyncio.sleep(1.2)
    print(f"OVER    caller silent {await c.quiet_after(began):.2f}s after the interruption was sent (includes making the voice)")
    await speaking
    await c.line()
    said = [e["text"] for e in await c.events("user")]
    print("        heard while interrupting:", said[-1])
    await c.page.locator("button.bg-alarm").click()
    await c.page.wait_for_selector("[data-testid=verdict]", timeout=30000)
    print("        report:", await c.page.inner_text("[data-testid=verdict]"))
    again = c.page.get_by_role("button", name="Try this moment again")
    print("        moments to retry:", await again.count())
    if await again.count():
        await again.first.click()
        await c.answer()
        line = await c.line()
        await c.say("मैं फ़ोन पर अपने बैंक के बारे में बात नहीं करती। मैं फ़ोन रख रही हूँ।")
        await c.ending()
        await c.page.wait_for_selector("[data-testid=retried]", timeout=30000)
        await c.page.wait_for_timeout(500)
        await c.page.screenshot(path=OUT / "phone-retry.png")
        print("RETRY   same line:", line["text"][:60], "|", await c.page.inner_text("[data-testid=verdict]"), "|", (await c.page.inner_text("[data-testid=retried]")).replace("\n", " "))


async def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        rest = client()

        async def one(name):
            page = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            await page.add_init_script(HOOK)
            try:
                await globals()[name](Call(page, rest))
            except Exception as e:
                print(name.upper(), "FAILED", type(e).__name__, str(e)[:200], [x["type"] for x in await page.evaluate("__v.events")][-6:])
            await page.close()

        await asyncio.gather(*(one(n) for n in names))
        await b.close()

asyncio.run(main(sys.argv[1:]))

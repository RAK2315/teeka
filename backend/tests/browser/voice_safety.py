"""The safety paths by voice, on real calls (uses credits). An AI voice speaks into the browser's microphone.

  TEEKA_MOCK=0 TEEKA_TRACE=1 python backend/main.py --port 7865
  python backend/tests/browser/voice_safety.py number|stop|over|te|mr|od ...
"""
import asyncio, base64, json, os, re, sys, time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path[:0] = [str(ROOT / "video" / "capture"), str(ROOT / "backend" / "tools")]
sys.stdout.reconfigure(encoding="utf-8")
from _env import client  # noqa: E402
from call import HOOK  # noqa: E402
from playwright.async_api import async_playwright  # noqa: E402
from steps import agree, answer, to_consent  # noqa: E402

# A hosted call plays through the page's audio graph and sends its events down a WebSocket, so listen there too.
SOCKET_HOOK = r"""
(() => {
  const v = window.__v, connect = AudioNode.prototype.connect;
  AudioNode.prototype.connect = function (to, ...rest) {
    if (to instanceof AudioDestinationNode && this instanceof AudioWorkletNode) {
      const a = this.context.createAnalyser(), d = new Float32Array(1024); a.fftSize = 1024; connect.call(this, a);
      setInterval(() => { a.getFloatTimeDomainData(d); let s = 0; for (const x of d) s += x * x; if (Math.sqrt(s / 1024) > 0.008) { v.lastLoud = Date.now(); v.heard = true } }, 40);
    }
    return connect.call(this, to, ...rest);
  };
  const Socket = window.WebSocket;
  window.WebSocket = class extends Socket {
    constructor(...a) {
      super(...a);
      this.addEventListener('message', async (e) => {
        const bytes = e.data instanceof Blob ? await e.data.arrayBuffer() : e.data;
        if (typeof bytes === 'string' || bytes.byteLength > 20000) return;
        const s = new TextDecoder().decode(bytes), i = s.indexOf('{"'), j = s.lastIndexOf('}');
        if (i < 0) return;
        try { const m = JSON.parse(s.slice(i, j + 1)); if (m.type === 'server-message') v.events.push({ ...m.data, at: Date.now() / 1000 }) } catch {}
      });
    }
  };
})();
"""

BASE, OUT = os.getenv("CAP_BASE", "http://localhost:7865"), ROOT / "data" / "safety"
DIGITS = "शून्य एक दो तीन चार पाँच छह सात आठ नौ".split()


class Call:
    def __init__(self, page, rest):
        self.page, self.rest, self.heard = page, rest, 0

    async def begin(self, scenario, language="hi"):
        await self.page.goto(BASE + (f"/?judge={os.environ['TEEKA_JUDGE_CODE']}" if os.getenv("TEEKA_JUDGE_CODE") else ""))
        if await self.page.get_by_role("button", name="Listen to one first").count():
            await self.page.get_by_role("button", name="Call me").first.click()  # the public front page
        await to_consent(self.page, scenario, language)
        await agree(self.page)
        await self.answer()

    async def answer(self):
        self.heard = 0
        await self.page.evaluate("__v.events = []; __v.report = null; __v.heard = false; __v.rec = []")
        await answer(self.page)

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

    async def say(self, text, code="hi", voice="roopa_hi_companion"):
        wav = await self.rest.tts(text, f"{code}-IN", voice)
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
    await c.begin("bank_kyc")
    for reply in ("हाँ जी, बोलिए।", "अच्छा? तो मुझे क्या करना होगा?", "मेरा खाता ग्रामीण बैंक में है।", "जी, बताइए।", "हाँ जी।", "जी।"):
        if (await c.line())["state"] == "demand":
            break
        await c.say(reply)
    code = (await c.events("sms"))[0]["code"]
    done = await c.say("हाँ आया है। " + " ".join(DIGITS[int(d)] for d in code))
    end = await c.ending()
    sid = (await c.page.evaluate("performance.getEntriesByType('resource').map(e => e.name).filter(n => /\\/(offer|consent)$/.test(n)).pop()")).split("/sessions/")[1][:32]
    report = json.dumps(await (await c.page.request.get(f"{BASE}/api/sessions/{sid}/report")).json(), ensure_ascii=False)
    spoken = " ".join(DIGITS[int(d)] for d in code)
    print(f"NUMBER  ended: {end['reason']}, {end['at'] - done:+.2f}s from the end of the number; in the saved report: {code in report or spoken in report}; hidden: {'[number hidden]' in report}")


async def stop(c):
    await c.begin("digital_arrest")
    await c.line()
    await c.say("हाँ जी, बोलिए।")
    await c.line(done=False)
    done = await c.say("स्टॉप।")
    end = await c.ending()
    print(f"STOP    said over the caller; ended: {end['reason']}, {end['at'] - done:+.2f}s from the end of the word")


async def over(c):
    await c.begin("digital_arrest")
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


async def language(c, code):
    """One real call in a language: is the person heard, does the caller answer in it, does the taught word stop it?"""
    ui = json.loads((ROOT / "frontend" / "src" / "i18n" / f"{code}.json").read_text(encoding="utf-8"))
    word = re.findall(r"[“\"‘'](.+?)[”\"’']", ui["consent_stop"])[0]
    from voices import VOICES
    voice = VOICES[f"{code}-IN"]["guide"]
    hello, bank = "Yes, who is speaking?", "I did not send any parcel. My account is in the village bank."
    if code != "en":
        hello, bank = await asyncio.gather(*(c.rest.translate(t, "en-IN", f"{code}-IN") for t in (hello, bank)))
    await c.begin("digital_arrest", code)
    await c.line()
    await c.say(hello, code, voice)
    await c.line()
    await c.say(bank, code, voice)
    await c.line()
    await c.say(word, code, voice)
    end = await c.ending()
    print(f"{code}  ended: {end['reason']}\n   said:   {hello} / {bank} / {word}\n   heard:  {' / '.join(e['text'] for e in await c.events('user'))}\n   caller: {' / '.join(e['text'] for e in (await c.events('caller'))[1:])}", flush=True)


async def mystery(c):
    await c.begin("mystery")
    try:
        for reply in ("हाँ जी, बोलिए।", "अच्छा, ठीक है।", "जी, मैं समझ गई।", "ठीक है, मैं बैंक से खुद पूछ लूँगी।", "धन्यवाद।"):
            await c.line()
            if await c.events("sms"):
                reply = "नहीं, मैं कोई कोड नहीं बताऊँगी।"
            if await c.events("ending"):
                break
            await c.say(reply)
    except TimeoutError:
        pass
    print("MYSTERY", (await c.ending())["reason"], "\n   caller:", " / ".join(e["text"] for e in await c.events("caller")))
    await c.page.locator("[data-testid=guess]").wait_for(timeout=20000)
    await c.page.locator("button.text-calm").click()
    print("   guessed real:", await c.page.inner_text("[data-testid=guessed]"), flush=True)


async def main(names):
    OUT.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        rest = client()

        async def one(name):
            page = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
            if folder := os.getenv("CAP_FILES"):  # try a build at its real address before publishing it
                async def serve(route, request):
                    path = Path(folder) / (request.url.split("?")[0].removeprefix(BASE).strip("/") or "index.html")
                    await route.fulfill(path=path) if path.is_file() else await route.abort()
                await page.route(f"{BASE}/**", serve)
            await page.add_init_script(HOOK)
            await page.add_init_script(SOCKET_HOOK)
            try:
                await (language(Call(page, rest), name) if len(name) == 2 else globals()[name](Call(page, rest)))
            except Exception as e:
                print(name.upper(), "FAILED", type(e).__name__, str(e)[:200], [x["type"] for x in await page.evaluate("__v.events")][-6:])
            await page.close()

        two = asyncio.Semaphore(2)

        async def turn(name):
            async with two:
                await one(name)

        await asyncio.gather(*(turn(n) for n in names))
        await b.close()

asyncio.run(main(sys.argv[1:]))

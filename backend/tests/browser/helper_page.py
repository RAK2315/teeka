"""The calm helper's screen, against a stand-in for Sarvam: nothing is spent. Needs a built front end."""
import asyncio, base64, json, math, os, struct, sys, tempfile, threading, time
from pathlib import Path
os.environ.update(TEEKA_DATA=tempfile.mkdtemp(), TEEKA_MOCK="1")
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.stdout.reconfigure(encoding="utf-8")
import uvicorn
from playwright.async_api import async_playwright
from api.app import app
BASE, SHOTS = "http://localhost:7873", Path(__file__).resolve().parents[3] / "data"
MIC = "(() => { const g = navigator.mediaDevices.getUserMedia.bind(navigator.mediaDevices); window.mics = []; navigator.mediaDevices.getUserMedia = async (c) => { const s = await g(c); mics.push(...s.getTracks()); return s } })()"
tone = base64.b64encode(b"".join(struct.pack("<h", int(9000 * math.sin(i / 6))) for i in range(16000))).decode()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--mute-audio"])
        page = await b.new_page(viewport={"width": 390, "height": 844}); errors, sent, sockets = [], [], []
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.add_init_script(MIC)

        async def config(route):
            r = await route.fetch(); await route.fulfill(json={**await r.json(), "helper": True})
        status = {"code": 200}

        async def address(route):
            await route.fulfill(status=status["code"], json={"url": "wss://sarvam.test/call?x=1", "reference_id": "r"} if status["code"] == 200 else {"detail": "limit"})

        def talk(ws):
            sockets.append(ws)

            def heard(m):
                m = json.loads(m); sent.append(m)
                if "interaction_start" in m["type"]:
                    say = lambda t, **k: ws.send(json.dumps({"type": t, "origin": "server", "timestamp": 1, **k}))
                    say("server.action.interaction_connected", interaction_id="i")
                    say("server.media.audio_chunk", audio_base64=tone, format="linear16", sample_rate=16000, status="pending")
                    say("server.event.transcription", role="bot", content="नमस्ते। आराम से बताइए, क्या हुआ?")
                    say("server.event.transcription", role="user", content="उसने कहा खाता 9876 5432 10 बंद है")
            ws.on_message(heard)
        await page.route("**/api/config", config); await page.route("**/api/helper/**", address); await page.route_web_socket("wss://sarvam.test/**", talk)

        live = lambda: page.evaluate("mics.filter(t => t.readyState === 'live').length")
        await page.goto(BASE)
        await page.get_by_role("button", name="शांत सहायक").click()
        await page.wait_for_timeout(400); await page.screenshot(path=SHOTS / "help1.png", full_page=True)
        start = page.get_by_role("button", name="बात शुरू कीजिए")
        await start.click(); await page.get_by_test_id("helper-line").wait_for(); await page.wait_for_timeout(900)
        await page.screenshot(path=SHOTS / "help2.png")
        text = await page.locator("main").inner_text()
        assert "9876" not in text and "••••••" in text, text
        first = next(m for m in sent if "interaction_start" in m["type"]); print("start:", json.dumps(first, ensure_ascii=False)[:420])
        assert any("audio" in m["type"] for m in sent) and await live() == 1
        await page.get_by_role("button", name="कॉल खत्म कीजिए").click(); await page.wait_for_timeout(500)
        assert await live() == 0, "microphone left on after hanging up"
        await page.screenshot(path=SHOTS / "help3.png", full_page=True)
        await page.get_by_role("button", name="फिर से बात कीजिए").click(); await page.get_by_test_id("helper-line").wait_for(); await page.wait_for_timeout(700); assert await live() == 1
        sockets[-1].send(json.dumps({"type": "server.action.interaction_end", "origin": "server", "timestamp": 1}))
        again = page.get_by_role("button", name="फिर से बात कीजिए"); await again.wait_for(); await page.wait_for_timeout(300)
        assert await live() == 0, "microphone left on after the helper hung up"
        status["code"] = 429; await again.click(); await page.get_by_role("alert").wait_for()
        assert "1930" in await page.get_by_role("alert").inner_text() and await live() == 0
        print("overflow", await page.evaluate("document.documentElement.scrollWidth - innerWidth"), "errors", errors); assert not errors
        await b.close()

threading.Thread(target=lambda: uvicorn.run(app, port=7873, log_level="error"), daemon=True).start(); time.sleep(3)
asyncio.run(main()); print("helper page: all good")

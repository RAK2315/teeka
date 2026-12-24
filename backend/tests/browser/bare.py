"""Phase 1 check: the scripted call plays through the real Pipecat pipeline over WebRTC."""
import sys, time
from playwright.sync_api import sync_playwright
sys.stdout.reconfigure(encoding="utf-8")
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    page = b.new_page()
    page.on("console", lambda m: print("console:", m.text))
    page.goto("http://localhost:7860/bare"); page.click("#go")
    page.wait_for_function("document.getElementById('log').textContent.includes('ending')", timeout=70000)
    page.wait_for_function("document.getElementById('log').textContent.match(/\\[(closed|disconnected|failed)\\]/)", timeout=20000)
    print(page.inner_text("#log"))
    r = page.request.get(f"http://localhost:7860/api/sessions/{page.evaluate('sid')}/report").json()
    print(r["end_reason"], r["duration_ms"], [(t["state"], t["compliance"]) for t in r["turns"]])
    b.close()

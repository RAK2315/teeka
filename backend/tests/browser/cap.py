"""The server ends a call at its cap even if the browser does nothing. Uses a shortened cap."""
import os, sys, tempfile, threading, time
from pathlib import Path
os.environ.update(TEEKA_DATA=tempfile.mkdtemp(), TEEKA_MOCK="1")
sys.path.insert(0, str(Path(__file__).resolve().parents[2])); sys.stdout.reconfigure(encoding="utf-8")
import uvicorn
from playwright.sync_api import sync_playwright
import agent.bot as bot
bot.WRAP_UP_SECONDS, bot.CAP_SECONDS = 6, 18
from api.app import app
threading.Thread(target=lambda: uvicorn.run(app, port=7866, log_level="error"), daemon=True).start(); time.sleep(2)
with sync_playwright() as p:
    b = p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
    page = b.new_page(); page.goto("http://localhost:7866/bare"); page.click("#go")
    page.wait_for_function("/\\[(closed|disconnected|failed)\\]/.test(document.getElementById('log').textContent)", timeout=40000)
    r = page.request.get(f"http://localhost:7866/api/sessions/{page.evaluate('sid')}/report").json()
    print("cap:", r["end_reason"], r["duration_ms"], "ms"); assert r["end_reason"] == "timeout" and 5900 < r["duration_ms"] < 7000
    b.close()

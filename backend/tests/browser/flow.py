"""Consent to debrief in a real browser, several drills at once.

Start the server first:  TEEKA_MOCK_SPEED=4 python backend/main.py --port 7861
"""
import asyncio, sys
from pathlib import Path
from playwright.async_api import async_playwright

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:7861"
SHOTS = Path(sys.argv[2] if len(sys.argv) > 2 else "shots"); SHOTS.mkdir(exist_ok=True, parents=True)
RUNS = [  # name, language index, scenario index, persona, english, viewport
    ("hi-arrest", 0, 0, "wavering", False, (1280, 900)), ("hi-arrest-en", 0, 0, "compliant", True, (1280, 900)),
    ("ta-arrest", 1, 0, "resistant", False, (390, 844)), ("bn-bank", 2, 1, "compliant", False, (390, 844)),
    ("hi-otp", 0, 1, "otp", True, (1280, 900)), ("hi-stopbutton", 0, 2, "silent", True, (390, 844)),
]

LIMIT = asyncio.Semaphore(2)  # each call is a full WebRTC session; more than this starves the machine

async def drill(browser, name, *rest):
    async with LIMIT:
        await one(browser, name, *rest)

async def one(browser, name, lang, scenario, persona, english, size):
    ctx = await browser.new_context(viewport={"width": size[0], "height": size[1]})
    page = await ctx.new_page(); errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    await page.goto(BASE)
    await page.locator("input[name=language]").nth(lang).check()
    await page.locator("input[name=scenario]").nth(scenario).check()
    if english: await page.locator("input[type=checkbox]").check()
    await page.locator("select").select_option(persona)
    if name in ("hi-arrest", "ta-arrest"): await page.screenshot(path=SHOTS / f"{name}-1-consent.png", full_page=True)
    await page.locator("button.bg-ink").click()
    await page.wait_for_timeout(600); await page.screenshot(path=SHOTS / f"{name}-2-ringing.png")
    await page.locator("button", has=page.locator("span.bg-calm")).click()
    await page.wait_for_selector("[data-testid=timer]", timeout=20000)
    await page.wait_for_timeout(5500); await page.screenshot(path=SHOTS / f"{name}-3-live.png")
    if name == "hi-stopbutton": await page.locator("button.bg-alarm").click()
    await page.wait_for_selector(".bg-calm.min-h-dvh", timeout=70000); began = asyncio.get_running_loop().time()
    await page.wait_for_selector("[data-testid=verdict]", timeout=20000); wait = asyncio.get_running_loop().time() - began
    await page.wait_for_timeout(2200); await page.screenshot(path=SHOTS / f"{name}-4-report.png", full_page=True)
    overflow = await page.evaluate("document.documentElement.scrollWidth - innerWidth")
    print(f"{name:14} {await page.inner_text('[data-testid=verdict]')!r} moments={await page.locator('[data-testid=moment]').count()} overflow={overflow} goodbye_to_report={wait:.1f}s errors={errors}", flush=True)
    if name == "hi-arrest":
        b = page.locator("footer button").nth(1); await b.click(); await b.click(); await page.wait_for_selector("h1.text-3xl")
        print("   deleted:", await page.inner_text("h1"))
    await ctx.close()

async def main():
    sys.stdout.reconfigure(encoding="utf-8")
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required"])
        for r in await asyncio.gather(*(drill(b, *run) for run in RUNS), return_exceptions=True):
            if isinstance(r, Exception): print("FAILED", type(r).__name__, str(r)[:400])
        await b.close()
asyncio.run(main())

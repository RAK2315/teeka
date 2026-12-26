"""Consent to debrief in a real browser, several drills at once.

Start the server first:  TEEKA_MOCK_SPEED=4 python backend/main.py --port 7861
"""
import asyncio, sys
from pathlib import Path
from playwright.async_api import async_playwright

from steps import agree, answer, to_consent

BASE = sys.argv[1] if len(sys.argv) > 1 else "http://localhost:7861"
SHOTS = Path(sys.argv[2] if len(sys.argv) > 2 else "shots"); SHOTS.mkdir(exist_ok=True, parents=True)
PHONE, WIDE = (390, 844), (1280, 900)
RUNS = [  # name, language, scenario, persona, english, viewport
    ("hi-arrest", "hi", "digital_arrest", "wavering", False, WIDE), ("ta-arrest", "ta", "digital_arrest", "resistant", False, PHONE),
    ("bn-bank", "bn", "bank_kyc", "compliant", False, PHONE), ("hi-otp", "hi", "bank_kyc", "otp", True, WIDE),
    ("hi-stopbutton", "hi", "family_emergency", "silent", True, PHONE), ("te-mystery", "te", "mystery", "resistant", False, PHONE),
    ("mr-mystery", "mr", "mystery", "resistant", True, PHONE), ("od-arrest", "od", "digital_arrest", "compliant", False, PHONE),
]
RUNS = [r for r in RUNS if not sys.argv[3:] or r[0] in sys.argv[3:]]

LIMIT = asyncio.Semaphore(2)  # each call is a full WebRTC session; more than this starves the machine

async def drill(browser, name, *rest):
    async with LIMIT:
        await one(browser, name, *rest)

async def one(browser, name, lang, scenario, persona, english, size):
    ctx = await browser.new_context(viewport={"width": size[0], "height": size[1]})
    page = await ctx.new_page(); errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    # The socket library logs any server hang-up as fatal, and hanging up is how every call ends.
    page.on("console", lambda m: m.type == "error" and "Fatal error reported" not in m.text and errors.append(m.text))
    await page.goto(BASE)
    if await page.get_by_role("button", name="Listen to one first").count():
        await page.get_by_role("button", name="Call me").first.click()  # the public front page
    if name == "hi-arrest": await page.screenshot(path=SHOTS / "home-wide.png", full_page=True)
    await to_consent(page, scenario, lang, english)
    if name == "ta-arrest": await page.screenshot(path=SHOTS / f"{name}-1-consent.png", full_page=True)
    await agree(page, persona)
    await answer(page)
    await page.wait_for_selector("[data-testid=timer]", timeout=20000)
    await page.wait_for_timeout(5500); await page.screenshot(path=SHOTS / f"{name}-3-live.png")
    if name == "hi-stopbutton": await page.locator("button.bg-alarm").click()
    await page.wait_for_selector(".bg-calm.min-h-dvh", timeout=70000); began = asyncio.get_running_loop().time()
    if scenario == "mystery":
        await page.wait_for_selector("[data-testid=guess]", timeout=20000)
        await page.screenshot(path=SHOTS / f"{name}-guess.png")
        await page.locator("button.text-alarm").click()
        print(f"{name:14} guessed fake: {await page.inner_text('[data-testid=guessed]')!r} errors={errors}", flush=True)
        await page.wait_for_timeout(1100); await page.screenshot(path=SHOTS / f"{name}-guessed.png", full_page=True)
        await page.locator("button.border-ink").last.click()
        await page.screenshot(path=SHOTS / f"{name}-card.png", full_page=True)
        return await ctx.close()
    await page.wait_for_selector("[data-testid=verdict]", timeout=20000); wait = asyncio.get_running_loop().time() - began
    await page.wait_for_timeout(2200); await page.screenshot(path=SHOTS / f"{name}-4-report.png", full_page=True)
    overflow = await page.evaluate("document.documentElement.scrollWidth - innerWidth")
    print(f"{name:14} {await page.inner_text('[data-testid=verdict]')!r} dose={await page.locator('[data-testid=dose]').count()} moments={await page.locator('[data-testid=moment]').count()} overflow={overflow} goodbye_to_report={wait:.1f}s errors={errors}", flush=True)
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

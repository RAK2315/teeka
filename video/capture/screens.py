"""Pictures of the real screens, phone size, for the video and the README. Places no call, so it is free.

CAP_BASE=https://teeka-scam-drill.vercel.app python video/capture/screens.py

The two stamps on the card are the results of the two filmed calls: a booster after the first, held firm after the second.
"""
import asyncio, json, os
from pathlib import Path
from playwright.async_api import async_playwright

BASE = os.getenv("CAP_BASE", "http://localhost:7860")
OUT = Path(__file__).resolve().parents[1] / "public" / "screens"


async def home(b, card):
    page = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
    await page.add_init_script(f"localStorage.setItem('teeka-card', {json.dumps(json.dumps(card))})")
    await page.goto(BASE)
    if await page.get_by_role("button", name="Listen to one first").count():
        await page.get_by_role("button", name="Call me").first.click()
    await page.locator("input[type=checkbox]").first.set_checked(True)
    await page.locator("#card").wait_for()
    await page.evaluate("document.fonts.ready")
    return page


async def main():
    OUT.mkdir(exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome")
        for name, card in (("card-1", {"digital_arrest": "booster"}), ("card-2", {"digital_arrest": "booster", "bank_kyc": "held"})):
            page = await home(b, card)
            await page.locator("input[name=scenario]").nth(1).check()
            await page.evaluate("scrollTo(0, 0)")
            await page.wait_for_timeout(300)
            await page.screenshot(path=OUT / f"{name}.png")
        await page.locator("#now").wait_for(timeout=60000)
        await page.locator("[data-testid=now] summary").first.click()
        await page.locator("#now").evaluate("e => scrollTo(0, e.getBoundingClientRect().top + scrollY - 28)")
        await page.wait_for_timeout(400)
        await page.screenshot(path=OUT / "now.png")
        await page.get_by_role("button", name="calm helper").click()
        await page.wait_for_timeout(400)
        await page.screenshot(path=OUT / "helper-start.png")
        await b.close()

asyncio.run(main())

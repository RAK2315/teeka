"""README pictures, from mock drills. Start the server first:  python backend/main.py --port 7861

python backend/tests/browser/screenshots.py http://localhost:7861 docs/images
"""
import asyncio, sys
from pathlib import Path
from playwright.async_api import async_playwright

sys.stdout.reconfigure(encoding="utf-8")
BASE, OUT = sys.argv[1], Path(sys.argv[2])


async def drill(browser, name, scenario, persona, english, language=0, size=(1280, 860)):
    page = await browser.new_page(viewport={"width": size[0], "height": size[1]})
    await page.goto(BASE)
    await page.locator("input[name=language]").nth(language).check()
    await page.locator("input[name=scenario]").nth(scenario).check()
    if english:
        await page.locator("input[type=checkbox]").check()
    await page.locator("select").select_option(persona)
    if name == "arrest":
        await page.locator("select").evaluate("e => e.closest('label, div').style.visibility = 'hidden'")
        await page.screenshot(path=OUT / "consent.png", full_page=True)
    await page.locator("button.bg-ink").click()
    await page.locator("button", has=page.locator("span.bg-calm")).click()
    await page.wait_for_selector("[data-testid=timer]", timeout=20000)
    await page.wait_for_timeout(9000)
    if await page.locator("[data-testid=timer]").count():
        await page.screenshot(path=OUT / f"{name}-call.png")
    await page.wait_for_selector("[data-testid=verdict]", timeout=90000)
    await page.wait_for_timeout(2500)
    await page.screenshot(path=OUT / f"{name}-report.png", full_page=True)
    print(name, await page.inner_text("[data-testid=verdict]"), flush=True)
    await page.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        await asyncio.gather(drill(b, "arrest", 0, "wavering", True), drill(b, "bank-otp", 1, "otp", True))
        await drill(b, "tamil-phone", 0, "resistant", False, 1, (390, 844))
        await b.close()

asyncio.run(main())

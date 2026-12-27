"""The public page and both replays, on a desktop and a phone.  python public_page.py BASE_URL SHOTS_DIR"""
import asyncio, sys
from pathlib import Path
from playwright.async_api import async_playwright

BASE, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)


async def look(b, name, size, call):
    page, errors = await b.new_page(viewport={"width": size[0], "height": size[1]}), []
    page.on("pageerror", lambda e: errors.append(str(e)))
    page.on("console", lambda m: m.type == "error" and errors.append(m.text))
    await page.goto(BASE)
    await page.wait_for_timeout(900)
    await page.screenshot(path=OUT / f"{name}-0.png")
    height, at, n = await page.evaluate("document.body.scrollHeight"), 0, 0
    while at < height:
        n, at = n + 1, at + size[1] * 0.9
        await page.evaluate("y => scrollTo(0, y)", at)
        await page.wait_for_timeout(500 if n % 2 else 2200)
        if n < 24:
            await page.screenshot(path=OUT / f"{name}-{n}.png")
    wide = await page.evaluate("document.documentElement.scrollWidth - innerWidth")
    button = page.get_by_role("button", name="Hear that call") if call == 2 else page.get_by_role("button", name="Listen to the call").nth(call)
    await button.dblclick()  # an impatient visitor
    await page.wait_for_selector("[data-testid=timer]")
    await page.wait_for_timeout(5000)
    await page.screenshot(path=OUT / f"{name}-call.png")
    await page.locator("button.bg-alarm").click()
    await page.wait_for_selector("[data-testid=verdict]")
    note = await page.get_by_text("AI voice").count()
    print(name, "overflow", wide, "verdict", (await page.inner_text("[data-testid=verdict]")).replace("\n", " "), "| says AI voice:", bool(note), "| errors", errors)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required", "--mute-audio", "--disable-web-security"])  # so a copy served from this computer may ask the hosted server
        await asyncio.gather(look(b, "wide", (1366, 800), 0), look(b, "phone", (390, 844), 2))
        await b.close()

asyncio.run(main())

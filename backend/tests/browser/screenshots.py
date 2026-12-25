"""README pictures, from mock drills. Start the server first:  python backend/main.py --port 7861

python backend/tests/browser/screenshots.py http://localhost:7861 docs/images

The four pictures in the README's row are all phone screens of one size, so they line up.
"""
import asyncio, sys
from pathlib import Path
from playwright.async_api import async_playwright

sys.stdout.reconfigure(encoding="utf-8")
BASE, OUT = sys.argv[1], Path(sys.argv[2])
PHONE, WIDE = (390, 844), (1280, 860)


async def drill(browser, name, scenario, persona, english, language=0, size=PHONE):
    page = await browser.new_page(viewport={"width": size[0], "height": size[1]}, device_scale_factor=2 if size == PHONE else 1)
    # The mock-only controls are not part of the product, so they are left out of the pictures.
    await page.add_init_script("addEventListener('DOMContentLoaded', () => document.head.insertAdjacentHTML('beforeend', '<style>form:has([aria-label^=\"Mock mode\"]), label:has(select) { display: none !important }</style>'))")

    async def shot(file, top=None):
        if top:
            await page.locator(top).first.evaluate("e => scrollTo(0, e.getBoundingClientRect().top + scrollY - 28)")
            await page.wait_for_timeout(200)
        await page.screenshot(path=OUT / f"{file}.png")

    await page.goto(BASE)
    await page.locator("input[name=language]").nth(language).check()
    await page.locator("input[name=scenario]").nth(scenario).check()
    if english:
        await page.locator("input[type=checkbox]").check()
    await page.locator("select").evaluate("(e, v) => { Object.getOwnPropertyDescriptor(HTMLSelectElement.prototype, 'value').set.call(e, v); e.dispatchEvent(new Event('change', { bubbles: true })) }", persona)
    if name == "bank":
        await shot("phone-consent", "#consent")
    await page.locator("button.bg-ink").click()
    await page.locator("button", has=page.locator("span.bg-calm")).click()
    await page.wait_for_selector("[data-testid=timer]", timeout=20000)
    if name == "bank":
        await page.wait_for_selector("[data-testid=sms]", timeout=60000)
        await page.wait_for_timeout(1500)
        fits = await page.locator("button.bg-alarm").evaluate("e => e.getBoundingClientRect().bottom <= innerHeight")
        print("stop button visible with the message showing:", fits)
        await shot("phone-otp")
    elif name != "report":
        await page.wait_for_timeout(9000)
        await shot(f"{name}-call")
        return await page.close()
    await page.wait_for_selector("[data-testid=verdict]", timeout=90000)
    await page.wait_for_timeout(2500)
    if name == "report":
        await shot("phone-report")
        await shot("phone-moment", "[data-testid=moment]")
    if name == "bank":
        await page.set_viewport_size({"width": 880, "height": 700})
        await page.wait_for_timeout(500)
        await shot("report-otp")
    print(name, await page.inner_text("[data-testid=verdict]"), flush=True)
    await page.close()


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        await asyncio.gather(drill(b, "bank", 1, "otp", True), drill(b, "report", 0, "wavering", True))
        await asyncio.gather(drill(b, "arrest", 0, "wavering", True, size=WIDE), drill(b, "tamil-phone", 0, "resistant", False, 1))
        await b.close()

asyncio.run(main())

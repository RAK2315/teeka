"""Is this real? in a browser: sample notice, pasted text, spoken account, bad file, then on to a drill.
With TEEKA_MOCK=1 on the server it is free.  python check_page.py BASE_URL SHOTS_DIR"""
import asyncio, sys
from pathlib import Path
from playwright.async_api import async_playwright

sys.stdout.reconfigure(encoding="utf-8")
BASE, OUT = sys.argv[1], Path(sys.argv[2])
OUT.mkdir(parents=True, exist_ok=True)


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        page, errors = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2), []
        page.on("pageerror", lambda e: errors.append(str(e)))
        await page.goto(BASE)
        await page.locator("input[type=checkbox]").check()
        verdict = page.locator("[data-testid=check-verdict]")

        async def again():
            await page.get_by_role("button", name="Check something else").click()

        await page.get_by_role("button", name="Got a suspicious").click()
        await page.screenshot(path=OUT / "check-start.png")
        await page.get_by_role("button", name="Try a made-up").click()
        await verdict.wait_for(timeout=30000)
        await page.wait_for_timeout(300)
        await page.screenshot(path=OUT / "phone-check.png")
        await page.screenshot(path=OUT / "check-full.png", full_page=True)
        print("sample:", await verdict.inner_text())
        await page.get_by_role("button", name="Read this to me").click()
        await page.wait_for_timeout(1500)
        print("listen error:", await page.locator("[role=alert]").count())
        await again()
        await page.locator("input[type=file]").set_input_files({"name": "x.txt", "mimeType": "text/plain", "buffer": b"hello"})
        await page.locator("[role=alert]").wait_for()
        print("bad file:", await page.inner_text("[role=alert]"))
        await page.get_by_role("tab", name="Paste the text").click()
        await page.locator("textarea").fill("Your library books are ready to collect on Friday.")
        await page.get_by_role("button", name="Check it").click()
        await verdict.wait_for(timeout=30000)
        print("ordinary:", await verdict.inner_text())
        await again()
        await page.get_by_role("tab", name="Tell it aloud").click()
        await page.get_by_role("button", name="Start talking").click()
        await page.wait_for_timeout(2500)
        await page.get_by_role("button", name="I have finished").click()
        await page.locator("[data-testid=check-verdict], [role=alert]").first.wait_for(timeout=30000)
        print("voice:", await page.locator("[data-testid=check-verdict], [role=alert]").first.inner_text())
        practise = page.get_by_role("button", name="Practise this kind of call")
        if await practise.count():
            await practise.click()
            print("drill chosen:", await page.locator("input[name=scenario]:checked").evaluate("e => e.closest('label').innerText.split('\\n')[0]"))
        print("overflow", await page.evaluate("document.documentElement.scrollWidth - innerWidth"), "errors", errors)
        await b.close()

asyncio.run(main())

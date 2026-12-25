"""/demo with no backend, and the family-voice consent flow. Args: static base, live base, shots folder."""
import asyncio, sys
from playwright.async_api import async_playwright
STATIC, LIVE, SHOTS = sys.argv[1:4]
async def demo(b):
    page = await (await b.new_context(viewport={"width": 1280, "height": 900})).new_page(); bad = []
    page.on("requestfailed", lambda r: bad.append(r.url)); page.on("pageerror", lambda e: bad.append(str(e)))
    page.on("request", lambda r: None if r.url.startswith((STATIC, "data:", "blob:")) else bad.append("external " + r.url))
    await page.goto(STATIC + "/demo/")
    await page.locator("button", has=page.locator("span.bg-calm")).click()
    await page.wait_for_selector("[data-testid=timer]"); await page.wait_for_timeout(15000)
    await page.screenshot(path=f"{SHOTS}/demo-live.png")
    await page.wait_for_selector("[data-testid=verdict]", timeout=60000); await page.wait_for_timeout(1900)
    await page.screenshot(path=f"{SHOTS}/demo-report.png", full_page=True)
    dot = page.locator("svg [role=button] circle").first; await dot.click()
    print("demo:", await page.inner_text("[data-testid=verdict]"), "| first dot opens:", (await page.inner_text("[data-testid=exchange]"))[:40].replace("\n", " "), "| problems:", bad)
async def family(b):
    page = await (await b.new_context(viewport={"width": 390, "height": 844})).new_page(); bad = []
    page.on("pageerror", lambda e: bad.append(str(e)))
    await page.goto(LIVE); await page.locator("input[type=checkbox]").check(); await page.locator("input[name=scenario]").nth(2).check()
    await page.locator("select").select_option("compliant")
    await page.get_by_text("Show the sentence").click(); await page.get_by_text("Start recording").click()
    await page.wait_for_timeout(6500); await page.screenshot(path=f"{SHOTS}/family-recording.png", full_page=True)
    await page.get_by_text("Finish recording").click(); await page.get_by_text("Ready. The caller will use").wait_for(timeout=15000)
    await page.locator("main > section button.bg-ink.w-full").click(); await page.locator("button", has=page.locator("span.bg-calm")).click()
    await page.wait_for_selector("[data-testid=verdict]", timeout=70000)
    print("family:", await page.inner_text("[data-testid=verdict]"), "| problems:", bad)
async def main():
    sys.stdout.reconfigure(encoding="utf-8")
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream"])
        for r in await asyncio.gather(demo(b), family(b), return_exceptions=True):
            if isinstance(r, Exception): print("FAILED", str(r)[:500])
        await b.close()
asyncio.run(main())

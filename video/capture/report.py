"""Films the report of a call filmed by call.py: the same report data in the same page, through /demo. No credits.

python video/capture/report.py gives_in|holds_firm
"""
import asyncio, json, sys
from playwright.async_api import async_playwright

from capture import BASE, CLIPS, Take


async def main(name):
    report = json.loads((CLIPS / f"{name}.call.json").read_text(encoding="utf-8"))["report"]
    golden = {"audio": "", "placeholder": False, "duration_ms": 0, "events": [], "report": report}
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome")
        page = await b.new_page(viewport={"width": 1200, "height": 675}, device_scale_factor=1.6)
        await page.route("**/replay/golden.json", lambda r: r.fulfill(json=golden))
        await page.goto(BASE)
        await page.evaluate("document.fonts.ready")
        take = Take(f"{name}.report", page, (1200, 675), 1.6)
        # Load once so everything is cached, then film from a clean start.
        await page.goto(f"{BASE}/demo#report")
        await page.wait_for_selector("[data-testid=verdict]")
        await page.locator("input[type=checkbox]").first.check()
        await take.start()
        await page.wait_for_timeout(500)

        async def glide(selector, key, hold, nth=0, top=60):
            target = page.locator(selector).nth(nth)
            await target.evaluate("""(e, top) => new Promise((done) => {
              const from = scrollY, to = Math.min(e.getBoundingClientRect().top + scrollY - top, document.body.scrollHeight - innerHeight), t0 = performance.now(), ms = 900;
              const step = (t) => { const u = Math.min(1, (t - t0) / ms), k = 1 - (1 - u) ** 4; scrollTo(0, from + (to - from) * k); u < 1 ? requestAnimationFrame(step) : done() };
              requestAnimationFrame(step) })""", top)
            await take.mark(key, target)
            await page.wait_for_timeout(hold)

        await take.mark("verdict", page.locator("[data-testid=verdict]"))
        await page.wait_for_timeout(3500)
        await glide("section h2", "curve", 4000, top=40)
        if name == "gives_in":
            await glide("[data-testid=moment]", "moment", 4500, top=24)
            await take.mark("advice", page.locator("[data-testid=moment] .text-calm").first)
            await page.wait_for_timeout(2500)
        else:
            await glide("section.border-calm", "good", 5500, top=60)
        await take.finish()
        await b.close()

asyncio.run(main(sys.argv[1]))

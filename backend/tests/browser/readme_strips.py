"""Joins the README's phone pictures into three strips, so they stay one size on GitHub.  python readme_strips.py"""
import asyncio
from pathlib import Path
from playwright.async_api import async_playwright

ROOT = Path(__file__).resolve().parents[3]
IMAGES, FONTS = ROOT / "docs" / "images", ROOT / "video" / "public" / "fonts"
STRIPS = {
    "strip-try": [("Talk, or type", "phone-typed-agree"), ("Reply to the caller", "phone-typed-call"), ("See how you did", "phone-typed-report")],
    "strip-parents": [("You send a call", "phone-invite"), ("They read it first", "phone-invited"), ("They tell you, or not", "phone-share")],
    "strip-drill": [("You agree first", "phone-consent"), ("The pressure starts", "phone-otp"), ("See where you gave in", "phone-report"), ("Learn what to say", "phone-moment")],
    "strip-more": [("Try that moment again", "phone-retry"), ("Is this real?", "phone-check"), ("In your own language", "tamil-phone-call")],
    "strip-new": [("Your vaccine card", "phone-card"), ("Scams going round", "phone-now"), ("Talk it through", "phone-helper")],
}


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome")
        page = await b.new_page(viewport={"width": 1600, "height": 900})
        for name, items in STRIPS.items():
            cells = "".join(f'<figure><figcaption>{t}</figcaption><img src="{(IMAGES / f"{f}.png").as_uri()}"></figure>' for t, f in items)
            html = ROOT / "data" / "strip.html"
            html.write_text(f"""<style>
              @font-face {{ font-family: F; src: url({(FONTS / "poppins-latin-600-normal.woff2").as_uri()}) }}
              body {{ margin: 0 }} main {{ display: flex; justify-content: space-between; width: 1600px; box-sizing: border-box; padding: 44px {50 if len(items) == 4 else 130}px 54px; background: #d9d3c6 }}
              figure {{ margin: 0; width: 346px }} figcaption {{ font: 600 {31 if len(items) == 4 else 33}px F; color: #1c1a17; text-align: center; margin-bottom: 24px; white-space: nowrap }}
              img {{ display: block; width: 100%; box-sizing: border-box; border: 9px solid #0c0b0a; border-radius: 44px }}</style><main>{cells}</main>""", encoding="utf-8")
            await page.goto(html.as_uri())
            await page.evaluate("document.fonts.ready")
            await page.locator("main").screenshot(path=IMAGES / f"{name}.png")
        await b.close()

asyncio.run(main())

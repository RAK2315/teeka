"""The way in to a call, shared by the browser tests: card, consent, ringing."""
LANGUAGES = ["hi", "bn", "ta", "te", "mr", "gu", "kn", "ml", "pa", "od", "en"]


async def to_consent(page, scenario="digital_arrest", language="hi", english=True):
    await page.locator("input[type=checkbox]").first.set_checked(english)
    await page.locator("select[name=language]").select_option(f"{language}-IN")
    await page.locator(f"input[name=scenario][value={scenario}]").check()
    await page.locator("div.fixed button").click()
    await page.wait_for_selector("#consent")


async def agree(page, persona=None):
    if persona:
        await page.locator("select[name=persona]").select_option(persona)
    await page.locator("section[aria-labelledby=consent] button.bg-calm").click()
    await page.wait_for_selector("button span.bg-calm")


async def answer(page):
    await page.locator("button", has=page.locator("span.bg-calm")).click()

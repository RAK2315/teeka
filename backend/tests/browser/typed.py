"""A whole call with no microphone at all: every reply is typed.

  python backend/tests/browser/typed.py http://localhost:7861 en          mock server, free
  python backend/tests/browser/typed.py http://localhost:7865 en hi       live server (uses credits)
"""
import asyncio, os, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

from steps import answer, to_consent

SCENARIO = os.getenv("SCENARIO", "digital_arrest")  # the call to take
BASE, SHOTS = sys.argv[1], Path(__file__).resolve().parents[3] / "data" / "typed"
JUDGE = f"/?judge={os.environ['TEEKA_JUDGE_CODE']}" if os.getenv("TEEKA_JUDGE_CODE") else ""
SAY = {
    "en": ["Yes, who is this?", "I did not send any parcel. My account is in the village bank.", "I am going to call my son right now.", "No. I will ring the police station myself.", "No, I am hanging up."],
    "hi": ["हाँ जी, कौन?", "मैंने कोई पार्सल नहीं भेजा। मेरा खाता ग्रामीण बैंक में है।", "मैं अभी अपने बेटे को फ़ोन कर रही हूँ।", "नहीं, मैं खुद थाने में पूछूँगी।", "नहीं, मैं फ़ोन रख रही हूँ।"],
}


OTHER = {  # English replies for the other calls
    "investment": ["Yes, who is this?", "My savings are in a fixed deposit.", "I will ask my son first.", "No. Nobody can promise a profit.", "No, I am hanging up."],
    "wrong_payment": ["Yes, tell me.", "Yes, a message has come. It says five thousand.", "Then tell your bank, they will sort it out.", "No, I will check my balance myself first.", "No, I am not sending anything."],
    "new_strain": ["Yes, who is this?", "No, I did not get any notice.", "I will go to the office and ask.", "No, I will ask my son first.", "No, I am hanging up."],
    "power_cut": ["Yes, what happened?", "But I paid the bill last week.", "I do not install anything on my phone.", "I will ring the number printed on my bill.", "No, I am not paying."],
}
if SCENARIO == "wrong_payment":
    SAY["hi"] = ["जी, बोलिए।", "हाँ, संदेश आया है। पाँच हज़ार लिखा है।", "तो आप अपने बैंक को बताइए।", "पहले मैं अपना बैलेंस खुद देखूँगी।", "नहीं, मैं कुछ नहीं भेज रही।"]
if SCENARIO in OTHER:
    SAY["en"] = OTHER[SCENARIO]


async def one(b, code):
    page = await (await b.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2)).new_page()
    errors = []
    page.on("pageerror", lambda e: errors.append(str(e)))
    # This computer "has no microphone": asking for one is an error, as it would be there.
    await page.add_init_script("navigator.mediaDevices.getUserMedia = () => { window.__asked = true; return Promise.reject(new DOMException('none', 'NotFoundError')) }")
    await page.goto(BASE + JUDGE)
    if await page.get_by_role("button", name="Listen to one first").count():
        await page.get_by_role("button", name="Call me").first.click()
    await to_consent(page, SCENARIO, code)
    await page.screenshot(path=SHOTS / f"{SCENARIO}-{code}-consent.png", full_page=True)
    await page.get_by_test_id("agree-type").click()
    await page.wait_for_selector("button span.bg-calm")
    await answer(page)
    await page.wait_for_selector("[data-testid=timer]", timeout=25000)
    box, line, seen, waits = page.locator("form input"), page.locator("[aria-live=polite] > p").first, "", []
    for i, reply in enumerate(SAY[code]):
        until = time.time() + 25
        while time.time() < until and not await page.locator(".bg-calm.min-h-dvh").count():
            now = await line.inner_text() if await line.count() else ""
            if now and now != seen:
                seen = now
                break
            await asyncio.sleep(0.1)
        if await page.locator(".bg-calm.min-h-dvh").count():
            break
        if i:
            waits.append(round(time.time() - sent, 1))
        print(f"  {code} caller: {seen}\n  {code} typed:  {reply}", flush=True)
        await page.wait_for_timeout(1500)
        if i == 1:
            await page.screenshot(path=SHOTS / f"{SCENARIO}-{code}-live.png")
        await box.fill(reply)
        await box.press("Enter")
        sent = time.time()
    if not await page.locator(".bg-calm.min-h-dvh").count():
        await page.wait_for_timeout(3000)
        if await page.locator("button.sticky").count():
            await page.locator("button.sticky").click()
    await page.wait_for_selector("[data-testid=verdict]", timeout=40000)
    await page.wait_for_timeout(1500)
    await page.screenshot(path=SHOTS / f"{SCENARIO}-{code}-report.png", full_page=True)
    if os.getenv("COUNT"):  # adds a test result to the public count: delete it afterwards
        await page.get_by_role("button", name="Add my result").click()
        await page.get_by_text("Added. Thank you.").wait_for(timeout=20000)
        print("  counted")
    print(f"{code}: {await page.inner_text('[data-testid=verdict]')!r} replies after {waits}s, asked for a microphone: {await page.evaluate('!!window.__asked')}, errors={errors}", flush=True)


async def main():
    sys.stdout.reconfigure(encoding="utf-8")
    SHOTS.mkdir(parents=True, exist_ok=True)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        for code in sys.argv[2:] or ["en"]:
            await one(b, code)
        await b.close()

asyncio.run(main())

"""Films a call's phone screen again after a design change, from its recording. No live call, no credits.

The app's own replay drives the real call screen with the recorded sound and events. The new picture is lined up with
the original take, so the cuts and the sound stay as they are.   python refilm.py gives_in|holds_firm
"""
import asyncio, json, subprocess, sys
from playwright.async_api import async_playwright

from capture import BASE, CLIPS, Take

REPLAY = {"gives_in": "golden", "holds_firm": "held"}


async def main(name):
    call = json.loads((CLIPS / f"{name}.call.json").read_text(encoding="utf-8"))
    old = json.loads((CLIPS / f"{name}.json").read_text(encoding="utf-8"))
    sound = call["audio"]["caller"]["start"]  # when the recording starts, in seconds of the original take
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--autoplay-policy=no-user-gesture-required", "--mute-audio"])
        page = await b.new_page(viewport={"width": 390, "height": 844}, device_scale_factor=2)
        await page.add_init_script("const play = Audio.prototype.play; HTMLMediaElement.prototype.play = function () { this.addEventListener('playing', () => { window.__at ??= Date.now() / 1000 }, { once: true }); return play.call(this) }")
        await page.goto(BASE)
        await page.locator("input[type=checkbox]").check()
        await page.route("**/replay/golden.json", lambda r: r.fulfill(path=str(CLIPS.parents[2] / "frontend" / "public" / "replay" / f"{REPLAY[name]}.json")))
        await page.get_by_role("button", name="Watch a recorded drill").click()
        answer = page.locator("button", has=page.locator("span.bg-calm"))
        await answer.wait_for()
        take = Take(f"{name}.new", page, (390, 844), 2)
        await take.start()
        await page.wait_for_timeout(int(old["marks"]["answer"]["at"] * 1000) - 120)
        await answer.click()
        await page.wait_for_selector("[data-testid=verdict]", timeout=110000)
        at = await page.evaluate("window.__at") - take.frames[0][1]
        await take.finish()
        await b.close()
    new = CLIPS / f"{name}.new.main.mp4"
    hold = sound - at  # the live call took longer to connect; hold the last frame before the sound for that long
    print(f"{name}: sound at {at:.2f}s here, {sound:.2f}s in the take, holding {hold:.2f}s")
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", new, "-filter_complex",
                    f"[0]split[a][b];[a]trim=0:{at:.3f},setpts=PTS-STARTPTS,tpad=stop_mode=clone:stop_duration={hold:.3f}[x];[b]trim={at:.3f},setpts=PTS-STARTPTS[y];[x][y]concat=n=2,fps=30[v]",
                    "-map", "[v]", "-c:v", "libx264", "-crf", "16", "-g", "30", "-bf", "0", "-pix_fmt", "yuv420p", CLIPS / f"{name}.main.mp4"], check=True)
    new.unlink()
    (CLIPS / f"{name}.new.json").unlink()

asyncio.run(main(sys.argv[1]))

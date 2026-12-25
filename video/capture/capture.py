"""Films the real screens for the demo video. Start the server in live mode first (these shots place no call, so
they cost nothing):  TEEKA_MOCK=0 python backend/main.py --port 7865

python video/capture/capture.py ringing|consent

Frames come from Chrome's own screencast and become a constant 30 fps clip. Clicks and boxes are logged beside it.
"""
import asyncio, base64, json, os, shutil, subprocess, sys, time
from pathlib import Path
from playwright.async_api import async_playwright

BASE = os.getenv("CAP_BASE", "http://localhost:7865")
CLIPS = Path(__file__).resolve().parents[1] / "public" / "clips"
WORK = Path(__file__).resolve().parents[2] / "data" / "video" / "frames"


class Take:
    def __init__(self, name, page, css, dpr):
        self.name, self.page, self.css, self.dpr = name, page, css, dpr
        self.frames, self.marks, self.dir, self.done = [], {}, WORK / name, False
        shutil.rmtree(self.dir, ignore_errors=True)
        self.dir.mkdir(parents=True)

    async def start(self):
        self.cdp = await self.page.context.new_cdp_session(self.page)

        async def frame(f):
            if self.done:  # a last frame can arrive after the stop
                return
            path = self.dir / f"{len(self.frames):05}.jpg"
            path.write_bytes(base64.b64decode(f["data"]))
            self.frames.append((path, f["metadata"]["timestamp"]))
            await self.cdp.send("Page.screencastFrameAck", {"sessionId": f["sessionId"]})

        self.cdp.on("Page.screencastFrame", lambda f: asyncio.ensure_future(frame(f)))
        w, h = self.css
        await self.cdp.send("Page.startScreencast", {"format": "jpeg", "quality": 92, "maxWidth": int(w * self.dpr), "maxHeight": int(h * self.dpr)})

    async def mark(self, key, target, kind="box"):
        self.marks[key] = {"at": time.time(), "track": "main", "kind": kind, "box": await target.bounding_box()}

    async def finish(self):
        self.done = True
        await self.cdp.send("Page.stopScreencast")
        end, t0 = time.time(), self.frames[0][1]
        stamps = [t for _, t in self.frames] + [end]
        listing = "".join(f"file '{p.as_posix()}'\nduration {max(.001, stamps[i + 1] - stamps[i]):.4f}\n" for i, (p, _) in enumerate(self.frames))
        (self.dir / "list.txt").write_text(listing + f"file '{self.frames[-1][0].as_posix()}'\n", encoding="utf-8")
        CLIPS.mkdir(parents=True, exist_ok=True)
        file = f"{self.name}.main.mp4"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", self.dir / "list.txt", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2,format=yuv420p",
                        "-r", "30", "-fps_mode", "cfr", "-c:v", "libx264", "-crf", "16", "-g", "30", "-bf", "0", CLIPS / file], check=True)
        for m in self.marks.values():
            m["at"] = round(m["at"] - t0, 3)
        track = {"file": f"clips/{file}", "start": 0, "seconds": round(end - t0, 2), "css": {"w": self.css[0], "h": self.css[1]}}
        (CLIPS / f"{self.name}.json").write_text(json.dumps({"beat": self.name, "fps": 30, "ok": True, "seconds": track["seconds"], "tracks": {"main": track}, "marks": self.marks}, indent=1))
        shutil.rmtree(self.dir)
        print(f"{self.name}: {len(self.frames)} frames, {end - t0:.1f}s")


async def main(name):
    size, dpr = ((390, 844), 2) if name == "ringing" else ((1200, 675), 1.6)
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome", args=["--use-fake-device-for-media-stream", "--use-fake-ui-for-media-stream", "--mute-audio"])
        page = await b.new_page(viewport={"width": size[0], "height": size[1]}, device_scale_factor=dpr)
        await page.goto(BASE)
        await page.locator("input[type=checkbox]").check()
        agree, take = page.locator("button.bg-ink"), Take(name, page, size, dpr)
        await page.wait_for_timeout(500)
        if name == "ringing":
            await agree.click()
            await page.wait_for_selector(".ringing")
            await page.wait_for_timeout(400)
            await take.start()
            await page.wait_for_timeout(14500)
        else:
            section = page.locator("section[aria-labelledby=consent]")
            await section.evaluate("e => scrollTo(0, e.getBoundingClientRect().top + scrollY + 3)")
            # The caption sits over this secondary link, so it is left out of the shot. Nothing else is changed.
            await page.locator("main > div button.underline").evaluate("e => { e.style.visibility = 'hidden' }")
            await page.wait_for_timeout(400)
            await take.start()
            await page.wait_for_timeout(600)
            await take.mark("title", page.locator("#consent"))
            await take.mark("stop", section.locator("p.font-semibold").first)
            await take.mark("button", agree)
            await page.wait_for_timeout(9600)
            await take.mark("agree", agree, "click")
            await agree.click()
            await page.wait_for_timeout(4500)
        await take.finish()
        await b.close()

if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))

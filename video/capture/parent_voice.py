"""The elderly parent in the demo calls: Bulbul lines, lowered a little and slowed (paid, cached)."""
import asyncio, hashlib, json, subprocess, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "backend" / "tools"))
from _env import ROOT, client  # noqa: E402

OUT = ROOT / "data" / "video" / "parent"


def path_for(text: str) -> Path:
    return OUT / f"{hashlib.sha1(text.encode()).hexdigest()[:10]}.wav"


async def main():
    parts, c, limit = json.loads((HERE / "parent.json").read_text(encoding="utf-8")), client(), asyncio.Semaphore(3)
    OUT.mkdir(parents=True, exist_ok=True)

    async def one(text):
        out = path_for(text)
        raw = out.with_suffix(".raw.wav")
        if not raw.exists():
            async with limit:
                raw.write_bytes(await c.tts(text, "hi-IN", parts["voice"]))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af", "asetrate=24000*0.93,aresample=48000,atempo=1.0,volume=-3dB", "-ac", "1", out], check=True)

    await asyncio.gather(*(one(t) for k in ("gives_in", "holds_firm") for s, v in parts[k].items() if s != "scenario" for t in v))
    print("parent lines ready:", len(list(OUT.glob("*.raw.wav"))))


if __name__ == "__main__":
    asyncio.run(main())

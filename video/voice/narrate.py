"""Narration for the demo video, one Bulbul request per sentence (paid). Raw takes are cached.

python video/voice/narrate.py sample VOICE [VOICE ...]   the opening beats in each voice, for choosing
python video/voice/narrate.py all VOICE                  every sentence
"""
import asyncio
import json
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "backend" / "tools"))
from _env import ROOT, client  # noqa: E402

OUT, RATE = ROOT / "data" / "video" / "voice", 24000


async def main():
    mode, voices = sys.argv[1], sys.argv[2:]
    script = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
    if mode == "sample":
        script = [s for s in script if s["beat"] in ("hook", "promise")]
    c, limit = client(), asyncio.Semaphore(3)

    async def take(voice, s):
        path = OUT / voice / f"{s['id']}.wav"
        if not path.exists():
            path.parent.mkdir(parents=True, exist_ok=True)
            async with limit:
                path.write_bytes(await c.tts(s["text"], "en-IN", voice))
        return path

    for voice in voices:
        paths = await asyncio.gather(*(take(voice, s) for s in script))
        if mode == "sample":
            with wave.open(str(OUT / f"sample-{voice}.wav"), "wb") as w:
                w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
                for p in paths:
                    with wave.open(str(p)) as r:
                        assert r.getframerate() == RATE
                        w.writeframes(r.readframes(r.getnframes()) + bytes(int(RATE * 0.45) * 2))
                print(voice, f"{w.tell() / RATE:.1f}s")


asyncio.run(main())

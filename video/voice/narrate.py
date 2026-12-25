"""Narration for the demo video, one Bulbul request per sentence (paid). Raw takes are cached.

python video/voice/narrate.py sample VOICE [VOICE ...]   the opening beats in each voice, for choosing
python video/voice/narrate.py all VOICE                  every sentence, plus the whole narration joined up

Each sentence is trimmed of silence and played at TEMPO (pitch kept) into <voice>/final/.
Raw takes are named after their text, so an edited sentence gets a new take.
"""
import asyncio
import hashlib
import json
import re
import subprocess
import sys
import wave
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "backend" / "tools"))
from _env import ROOT, client  # noqa: E402

OUT, RATE = ROOT / "data" / "video" / "voice", 24000
TEMPO = 1.05
TRIM = "silenceremove=start_periods=1:start_threshold=-50dB:start_silence=0.03"


async def main():
    mode, voices = sys.argv[1], sys.argv[2:]
    script = json.loads((HERE / "script.json").read_text(encoding="utf-8"))
    if mode == "sample":
        script = [s for s in script if s["beat"] in ("hook", "promise")]
    c, limit = client(), asyncio.Semaphore(3)

    async def take(voice, s):
        raw = OUT / voice / f"{s['id']}-{hashlib.sha1(s['text'].encode()).hexdigest()[:8]}.wav"
        path = OUT / voice / "final" / f"{s['id']}.wav"
        path.parent.mkdir(parents=True, exist_ok=True)
        if not raw.exists():
            async with limit:
                raw.write_bytes(await c.tts(s["text"], "en-IN", voice))
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", raw, "-af",
                        f"{TRIM},areverse,{TRIM},afade=d=0.04,areverse,afade=d=0.01,volume=-4dB,atempo={TEMPO}",
                        "-ar", str(RATE), "-ac", "1", "-c:a", "pcm_s16le", path], check=True)
        return path

    for voice in voices:
        paths = await asyncio.gather(*(take(voice, s) for s in script))
        with wave.open(str(OUT / f"{mode}-{voice}.wav"), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
            for s, p in zip(script, paths):
                with wave.open(str(p)) as r:
                    print(f"{s['id']:9} {r.getnframes() / RATE:5.1f}s")
                    w.writeframes(r.readframes(r.getnframes()) + bytes(int(RATE * 0.45) * 2))
            print(voice, f"{w.tell() / RATE:.1f}s with pauses")
        if mode == "all":
            for_video(voice, script)


def for_video(voice, script):
    """Level each sentence to -19 dBFS for the edit, and list the lengths beside them."""
    public, listing = HERE.parent / "public" / "voice", []
    public.mkdir(parents=True, exist_ok=True)
    for s in script:
        src, dst = OUT / voice / "final" / f"{s['id']}.wav", public / f"{s['id']}.wav"
        report = subprocess.run(["ffmpeg", "-i", src, "-af", "volumedetect", "-f", "null", "-"], capture_output=True, text=True).stderr
        mean = float(re.search(r"mean_volume: (\S+)", report)[1])
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", src, "-af", f"volume={-19 - mean}dB,alimiter=limit=0.84:level=0", "-ar", "48000", dst], check=True)
        with wave.open(str(dst)) as r:
            listing.append({**s, "seconds": round(r.getnframes() / r.getframerate(), 3)})
    (public / "voice.json").write_text(json.dumps(listing, indent=1), encoding="utf-8")


asyncio.run(main())

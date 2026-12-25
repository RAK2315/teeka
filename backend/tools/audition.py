"""Phase 10: the shortlisted voices back to back, one file per role, each announced by number.

Writes data/audition/<role>.wav. Clips are rendered with Sarvam (one request per voice, paid);
the spoken numbers use the voice built into Windows, which is free.
"""
import asyncio
import io
import subprocess
import wave

from _env import ROOT, client

from scenarios.definitions import lines
from voices import SHORTLIST

LINE = {"officer": "accusation", "senior": "escalation"}
NUMBERS = ["one", "two", "three", "four", "five", "six"]
RATE = 24000


def number_clip(word: str, folder) -> bytes:
    path = folder / f"_{word}.wav"
    script = (
        "Add-Type -AssemblyName System.Speech; $s = New-Object System.Speech.Synthesis.SpeechSynthesizer; "
        "$f = New-Object System.Speech.AudioFormat.SpeechAudioFormatInfo(24000, 'Sixteen', 'Mono'); "
        f"$s.SetOutputToWaveFile($args[0], $f); $s.Speak('{word}'); $s.Dispose()"
    )
    subprocess.run(["powershell", "-NoProfile", "-Command", "& {" + script + "}", f"'{path}'"], check=True)
    data = frames(path.read_bytes())
    path.unlink()
    return data


def frames(wav: bytes) -> bytes:
    with wave.open(io.BytesIO(wav)) as w:
        assert (w.getframerate(), w.getnchannels(), w.getsampwidth()) == (RATE, 1, 2), w.getparams()
        return w.readframes(w.getnframes())


async def main():
    c, folder = client(), ROOT / "data" / "audition"
    folder.mkdir(parents=True, exist_ok=True)
    spoken = {n: number_clip(n, folder) for n in NUMBERS}
    pause = lambda seconds: bytes(int(RATE * seconds) * 2)  # noqa: E731
    for role, voices in SHORTLIST.items():
        text = lines("hi-IN", "digital_arrest", LINE[role])[0].text
        clips = await asyncio.gather(*(c.tts(text, "hi-IN", v) for v in voices))
        with wave.open(str(folder / f"{role}.wav"), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(RATE)
            for n, voice, clip in zip(NUMBERS, voices, clips):
                at = w.tell() / RATE
                w.writeframes(spoken[n] + pause(0.4) + frames(clip) + pause(1.0))
                print(f"{role} {n}: {voice} at {at:.1f}s")
    print("Choose, then edit VOICES in backend/voices.py")


asyncio.run(main())

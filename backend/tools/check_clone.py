"""Voice cloning end to end on the real API (uses credits). An AI voice plays the relative, so nobody's voice is copied.

python backend/tools/check_clone.py
"""
import asyncio
import io
import time
import uuid
import wave

from _env import client

from agent import family_voice
from db import DB
from scenarios.definitions import lines


async def main():
    c, db, sid = client(), DB(":memory:"), uuid.uuid4().hex
    sentence = family_voice.ask(sid, "hi-IN")
    print("relative reads:", sentence)
    clip = await c.tts(sentence, "hi-IN", "kabir_hi_conversational")
    wrong = await c.tts("नमस्ते, मैं कुछ और ही बोल रहा हूँ और यह वह वाक्य नहीं है जो स्क्रीन पर लिखा है।", "hi-IN", "kabir_hi_conversational")
    try:
        await family_voice.prepare(sid, "hi-IN", wrong, c, db)
        print("WRONG: another sentence was accepted")
    except family_voice.ConsentError as e:
        print("another sentence is refused:", e)
    began = time.time()
    try:
        await family_voice.prepare(sid, "hi-IN", clip, c, db)
        clips = family_voice.clips(sid, "hi-IN")
        with wave.open(io.BytesIO(clip)) as w:
            print(f"cloned from {w.getnframes() / w.getframerate():.0f}s of speech; {len(clips)} lines ready in {time.time() - began:.0f}s")
        text = lines("hi-IN", family_voice.SCENARIO, "distress")[0].text
        pcm = clips[text]
        heard = await c.stt(_wav(pcm), "hi-IN")
        print("a line in the cloned voice:", text, "\nheard back:", heard)
    finally:
        await family_voice.cleanup(sid, c, db)
    print("voice deleted at Sarvam and here:", db.voice(sid) is None and family_voice.clips(sid, "hi-IN") is None)


def _wav(pcm: bytes) -> bytes:
    out = io.BytesIO()
    with wave.open(out, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(family_voice.RATE)
        w.writeframes(pcm)
    return out.getvalue()


asyncio.run(main())

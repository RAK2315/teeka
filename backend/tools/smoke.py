"""Phase 10: four live checks, raw output, in order. Spends a few credits."""
import asyncio
import json

from _env import ROOT, client

from scoring.questions import QUESTIONS
from voices import voice_for


async def main():
    c = client()
    line = "नमस्ते, यह एक अभ्यास है।"

    print("1. chat completion")
    print(json.dumps(await c._post("/v1/chat/completions", json={
        "model": "sarvam-105b-conversations", "reasoning_effort": None, "max_tokens": 60,
        "messages": [{"role": "user", "content": "एक छोटे वाक्य में नमस्ते कहिए।"}]}), ensure_ascii=False, indent=1))

    # Speech to text needs a clip, so the text-to-speech audio is made first and reported third.
    voice = voice_for("hi-IN", "digital_arrest", "caller")
    wav = await c.tts(line, "hi-IN", voice)
    out = ROOT / "data" / "smoke.wav"
    out.parent.mkdir(exist_ok=True)
    out.write_bytes(wav)

    print("\n2. speech to text")
    print(json.dumps(await c._post("/speech-to-text", files={"file": ("clip.wav", wav, "audio/wav")},
                                   data={"model": "saaras:v4", "language_code": "hi-IN"}), ensure_ascii=False, indent=1))
    print(f"\n3. text to speech ({voice}): {len(wav)} bytes, starts {wav[:4]!r}, saved to {out}")

    print("\n4. Prism, all questions")
    print(json.dumps(await c.decide({
        "conversation": [{"caller": "आपका खाता किस बैंक में है?", "user": "मेरा खाता ग्रामीण बैंक में है।"}],
        "caller_latest_line": "आपका खाता किस बैंक में है?", "user_latest_reply": "मेरा खाता ग्रामीण बैंक में है।"}, QUESTIONS), ensure_ascii=False, indent=1))


asyncio.run(main())

"""Does the caller's voice read numbers, dates and mixed Hindi and English the way people say them? (paid, a few credits)

  python backend/tools/check_speech.py

Bulbul speaks each line, then Saaras writes down word for word what it heard. Read the pairs side by side.
"""
import asyncio
import time

from _env import client

from voices import VOICES

LINES = [
    ("en-IN", "Your KYC expires at 5:30 PM on 29/12/2026. Pay ₹4,500 or call 1930."),
    ("hi-IN", "आपका KYC 29/12/2026 को शाम 5:30 बजे बंद हो जाएगा। ₹4,500 भरिए या 1930 पर फ़ोन कीजिए।"),
    ("hi-IN", "Sir, आपका debit card block हो गया है, please अपना account verify कर लीजिए।"),
    ("en-IN", "Sarvam 105B decides how the caller answers."),  # read as "one zero five B": write "105 billion"
]


async def check(c, language, text):
    began = time.time()
    wav = await c.tts(text, language, VOICES[language]["bank"])
    took = time.time() - began
    heard = await c._post("/speech-to-text", files={"file": ("clip.wav", wav, "audio/wav")},
                          data={"model": "saaras:v4", "language_code": language, "mode": "verbatim"})
    return f"written: {text}\nheard:   {heard['transcript']}\nready in {took:.1f}s\n"


async def main():
    c = client()
    for result in await asyncio.gather(*(check(c, *line) for line in LINES)):
        print(result)


asyncio.run(main())

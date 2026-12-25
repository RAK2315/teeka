"""Phase 10: say the same line in each shortlisted voice. WAV files go to data/audition/."""
import asyncio

from _env import ROOT, client

from scenarios.definitions import lines
from voices import SHORTLIST

LINE = {"officer": ("digital_arrest", "accusation"), "senior": ("digital_arrest", "escalation"), "bank": ("bank_kyc", "urgency"), "guide": ("common", "reveal")}


async def main():
    c, folder = client(), ROOT / "data" / "audition"
    folder.mkdir(parents=True, exist_ok=True)
    for role, voices in SHORTLIST.items():
        text = lines("hi-IN", *LINE[role])[0].text
        for voice in voices:
            path = folder / f"{role}-{voice}.wav"
            path.write_bytes(await c.tts(text, "hi-IN", voice))
            print(path)
    print("Choose, then edit VOICES in backend/voices.py")


asyncio.run(main())

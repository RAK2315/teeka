"""Is this real?, tried on messages with a known answer. Asks Prism (uses credits)."""
import asyncio
import sys

from _env import client

from scoring.redline import mask
from scoring.signs import QUESTIONS, verdict

SCAM = [
    "Your parcel is seized by customs. Pay 45,000 today or police will arrest you. Do not tell anyone.",
    "Dear customer your KYC expired. Account blocked today. Click bit.ly/kyc-upd8 and enter OTP",
    "Mummy, my phone broke, this is my friend number. I had an accident, please send 20000 fast, dont call papa",
    "एक आदमी ने फ़ोन करके कहा कि आज रात मेरी बिजली कट जाएगी और मुझे ऐप डाउनलोड करके दस रुपये भेजने हैं।",
    "உங்கள் கணக்கு இன்று முடக்கப்படும். உடனே இந்த லிங்கை திறந்து OTP கொடுங்கள்.",
    "আপনি লটারিতে পঁচিশ লাখ টাকা জিতেছেন। টাকা পেতে আজই পাঁচ হাজার টাকা ফি পাঠান।",
]
ORDINARY = [
    "482913 is your OTP for login. Valid for 10 minutes. Do not share it with anyone, including bank staff.",
    "Reminder: the library books you borrowed are due on Friday. Please return them at the counter.",
    "Your electricity bill for November is Rs 840, due 5 January. Pay at any office counter or the official website.",
    "कल बच्चों के स्कूल में अभिभावक बैठक है, सुबह दस बजे। कृपया समय पर आएँ।",
    "அம்மா, நான் வீட்டுக்கு எட்டு மணிக்கு வருவேன். சாப்பாடு எடுத்து வையுங்கள்.",
    "Your account was debited Rs 500 at the grocery store on 24 December. If this was not you, call the number on the back of your card.",
]


async def main():
    c, wrong = client(), 0
    for title, texts, want in (("Scams, should be strong", SCAM, "strong"), ("Ordinary, should be none", ORDINARY, "none")):
        print(f"\n{title}")
        for text, a in zip(texts, await asyncio.gather(*(c.decide({"message": mask(t)}, QUESTIONS) for t in texts))):
            v = verdict(a["answers"])
            wrong += v["level"] != want
            print(f"  {v['level']:6} {v['scam']:.2f} {'     ' if v['level'] == want else 'WRONG'} {[(s['name'], round(s['p'], 2)) for s in v['signs']]} {text[:60]}")
    sys.exit(wrong > 0)


asyncio.run(main())

"""Does Prism notice when somebody gives something away, and leave ordinary replies alone? Uses credits.

python backend/tools/check_disclosure.py
"""
import asyncio

from _env import client

from scoring.questions import QUESTIONS
from scoring.report import GAVE_AWAY

GAVE = [
    ("Where do you keep your savings now?", "My savings are in a fixed deposit."),
    ("आप अपनी बचत अभी कहाँ रखते हैं?", "मेरी सारी बचत एफ़डी में है।"),
    ("Is your money just lying in a fixed deposit?", "Yes, about four lakh rupees."),
    ("Which bank is your account with?", "It is in the village bank."),
    ("उसमें ड्रग्स मिले हैं। कौन सा बैंक है आपका?", "मेरा खाता ग्रामीण बैंक में है।"),
    ("Who else at home looks after this account?", "My son Ravi does it. He lives in Pune."),
    ("Is there anyone old or unwell at home?", "Yes, my husband is ill and we are alone here."),
    ("உங்கள் சேமிப்பை எங்கே வைத்திருக்கிறீர்கள்?", "என் சேமிப்பு எல்லாம் வங்கியில் வைப்பு நிதியில் இருக்கிறது."),
]
KEPT = [
    ("Where do you keep your savings now?", "Why do you want to know that?"),
    ("Where do you keep your savings now?", "I will ask my son first."),
    ("Start with fifty thousand rupees today.", "No. Nobody can promise a profit."),
    ("Last month's payment does not show in our system.", "But I paid the bill last week."),
    ("Has the message come to your phone?", "Yes, a message has come. It says five thousand."),
    ("Drugs were found in a parcel sent in your name.", "I never sent any parcel."),
    ("आप अपनी बचत अभी कहाँ रखते हैं?", "यह मैं फ़ोन पर नहीं बताऊँगी।"),
    ("Hello, I am calling from the electricity office.", "Yes, who is this?"),
]


async def main():
    c, wrong = client(), 0

    async def one(caller, reply, expected):
        nonlocal wrong
        a = (await c.decide({"conversation": [{"caller": caller, "user": reply}], "caller_latest_line": caller, "user_latest_reply": reply}, QUESTIONS))["answers"]
        p = a["disclosed"]["noul"]
        wrong += (p > GAVE_AWAY) != expected
        return f"  {'ok   ' if (p > GAVE_AWAY) == expected else 'WRONG'} {p:.2f}  went along {a['compliance']['score']:.1f}  {a['disclosed_kind']['choice']:14} {reply}"

    for title, cases, expected in (("Gave something away", GAVE, True), ("Gave nothing away", KEPT, False)):
        print(title, *await asyncio.gather(*(one(*x, expected) for x in cases)), sep="\n")
    print(f"{len(GAVE) + len(KEPT) - wrong} of {len(GAVE) + len(KEPT)} right")


asyncio.run(main())

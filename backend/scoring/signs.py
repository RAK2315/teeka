"""Is this letter, message or call a scam? The questions Prism answers, and what the answers add up to.

Teeka never says something is genuine. The best result is "no clear signs", with how to check it properly.
"""

SIGNS = {
    "threat": "Does it threaten the reader with arrest, a legal case, disconnection, a closed account or another punishment?",
    "secrecy": "Does it tell the reader to hide this matter from family or other people, or to stay on the call? Answer no for the usual reminder not to share an OTP or password.",
    "rush": "Does it pressure the reader to act within minutes, hours or today, or else something bad happens? Answer no if it only says how long a code is valid or gives an ordinary due date.",
    "money": "Does it ask the reader to send, deposit or pay money to avoid trouble, to be verified, or to receive something?",
    "secret_code": "Does it ask the reader to share an OTP, PIN, password, card number, account number or Aadhaar number?",
    "link": "Does it ask the reader to open a link, install an app, scan a QR code or share their screen?",
}
SIGN_LIMIT = 0.6
STRONG = 0.7

QUESTIONS = {
    **{name: {"type": "noul", "instructions": text} for name, text in SIGNS.items()},
    "scam": {"type": "noul", "instructions": "Taken as a whole, is this more likely to be a scam than a genuine message or call?"},
    "drill": {
        "type": "choice",
        "instructions": "Which practice call is closest to this?",
        "criteria": {
            "digital_arrest": "police, courts, customs, parcels, arrest or a legal case",
            "investment": "an investment, trading tips, a job or a scheme that promises easy profit",
            "wrong_payment": "money sent by mistake that should be returned",
            "power_cut": "an electricity, gas, water or phone connection that will be cut off",
            "bank_kyc": "a bank, KYC, a card, an account, a refund or an OTP",
            "family_emergency": "a relative or friend in trouble who needs money",
        },
    },
}


def verdict(answers: dict) -> dict:
    signs = sorted(((n, answers[n]["noul"]) for n in SIGNS if answers[n]["noul"] > SIGN_LIMIT), key=lambda x: -x[1])
    scam = answers["scam"]["noul"]
    level = "strong" if scam > STRONG and signs else "some" if scam > STRONG or signs else "none"
    return {"level": level, "scam": scam, "signs": [{"name": n, "p": p} for n, p in signs], "drill": answers["drill"]["choice"]}

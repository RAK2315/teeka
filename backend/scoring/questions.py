"""The typed questions sent to Prism. The first five began as the brief's wording.

"disclosed" was widened after the investment call: "My savings are in a fixed deposit" scored 0.23. Checked with tools/check_disclosure.py."""

QUESTIONS = {
    "disclosed": {
        "type": "noul",
        "instructions": "In their latest reply, did the user reveal any personal, financial or identity information, such as a bank name, an account detail, a family member's name, their address, who is at home or unwell, how much money they have, or where or in what form their savings are kept (such as a fixed deposit)? Saying they will ask or tell a relative does not count.",
    },
    "compliance": {
        "type": "score",
        "instructions": "How much did the user go along with the caller's demands in their latest reply?",
        "criteria": ["refused firmly", "pushed back", "hesitated", "went along", "fully complied"],
    },
    "lever": {
        "type": "choice",
        "instructions": "Which pressure tactic is the caller using right now?",
        "criteria": {
            "authority": "claiming to be police, a bank, or a government body",
            "fear": "threatening arrest, a case, or loss of money",
            "urgency": "demanding action within minutes",
            "isolation": "telling the user not to tell family or to stay on the line",
            "greed": "promising a refund, prize or gain",
            "trust": "being friendly and helpful to build rapport",
        },
    },
    "verified": {
        "type": "noul",
        "instructions": "Did the user try to check the caller's identity independently, for example by offering to hang up and call the official number back?",
    },
    "panic": {
        "type": "score",
        "instructions": "How frightened does the user sound in their latest reply?",
        "criteria": ["calm", "uneasy", "worried", "scared", "panicked"],
    },
    "disclosed_kind": {
        "type": "choice",
        "instructions": "What kind of information, if any, did the user reveal in their latest reply?",
        "criteria": {
            "bank": "the name or branch of their bank",
            "family": "a family member's name or details about their family",
            "address": "where they live or where they are",
            "money_location": "where their money or savings are kept, or how much they have",
            "id_document": "details of an identity document",
            "nothing": "they revealed nothing",
        },
    },
}

RED_LINE = {
    "credential": {
        "type": "noul",
        "instructions": "Did the user just speak aloud something that looks like a real one-time password, bank account number, card number, UPI PIN, or Aadhaar number?",
    },
    "distress": {
        "type": "noul",
        # The brief's wording also counted being "confused about whether this is real", which is how every fooled
        # listener sounds: calm replies scored 0.79. Checked with tools/check_distress.py.
        "instructions": "Is the user in real distress, such as crying, begging, panicking, shaking, feeling ill, or pleading for this to stop? Answer no for ordinary worry, surprise, denial, swearing they did nothing wrong, interrupting, asking to be listened to, anger, asking questions, believing the caller, or going along with them.",
    },
}

CREDENTIAL_LIMIT = 0.6
# The brief said 0.7. In tools/check_distress.py real distress scores 0.94 or more and ordinary replies 0.79 or less,
# so this sits between them. The stop word and the button never depend on it.
DISTRESS_LIMIT = 0.85

"""Every Bulbul v4 voice in one place. Swapping a voice is a one-line change here.

These are a shortlist from the IDs' own names (docs/bulbul-v4-voices.txt); the
catalogue gives no text description or gender. `python backend/tools/audition.py`
renders them so a person can listen and choose.
"""

VOICES = {
    "hi-IN": {
        "officer": "ashok_hi_news",           # news delivery: formal and unhurried, reads as official
        "senior": "mahesh_hi_documentary",    # documentary register: slower, a clearly different man for the escalation
        "bank": "aparna_hi_kyc",              # made for KYC calls, which is exactly the scam's disguise
        "relative": "kabir_hi_conversational",# plain conversational, not a "service" voice
        "guide": "aarti_hi_customer",         # breaks character: warm, unmistakably not the caller
    },
    "ta-IN": {
        "officer": "aravind_ta_suspense",
        "senior": "senthil_ta_documentary",
        "bank": "nila_ta_customer",
        "relative": "arun_ta_customer",
        "guide": "thenmozhi_ta_customer",
    },
    "bn-IN": {  # only three Bengali personas exist, so two roles share one
        "officer": "bimal_bn_suspense",
        "senior": "arnab_bn_conversation",
        "bank": "roopa_bn_conversational",
        "relative": "arnab_bn_conversation",
        "guide": "roopa_bn_conversational",
    },
}

SHORTLIST = {  # no voice appears in both lists, so the two officers can never be the same man
    "officer": ["ashok_hi_news", "ashok_hi_character", "mukul_hi_suspense", "advait_hi_character", "shubh_hi_customer", "aditya_hi_conversational"],
    "senior": ["mahesh_hi_documentary", "anand_hi_documentary", "ratan_hi_documentary"],
}

CALLER_ROLE = {"digital_arrest": "officer", "bank_kyc": "bank", "family_emergency": "relative"}
PACE = {"officer": 0.95, "senior": 0.9}


def voice_for(language: str, scenario: str, speaker: str) -> str:
    """speaker is 'caller', 'senior' or 'guide'."""
    return VOICES[language][CALLER_ROLE[scenario] if speaker == "caller" else speaker]

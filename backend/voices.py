"""Every Bulbul v4 voice in one place. Swapping a voice is a one-line change here.

These are a shortlist from the IDs' own names (docs/bulbul-v4-voices.txt); the
catalogue gives no text description or gender. `python backend/tools/audition.py`
renders them so a person can listen and choose.
"""

from scenarios.definitions import STRAIN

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
    "te-IN": {
        "officer": "raviteja_te_narration",
        "senior": "venkat_te_narration",
        "bank": "bindu_te_customer",
        "relative": "charan_te_companion",
        "guide": "sravani_te_companion",
    },
    "mr-IN": {
        "officer": "soham_mr_narration",
        "senior": "mukul_mr_stories",
        "bank": "ishita_mr_conversational",
        "relative": "nilesh_mr_conversation",
        "guide": "neha_mr_narration",
    },
    "gu-IN": {  # one Gujarati man in the catalogue, so the senior officer borrows a Hindi voice
        "officer": "bhavik_gu_conversation",
        "senior": "mahesh_hi_documentary",
        "bank": "pooja_gu_customer",
        "relative": "bhavik_gu_conversation",
        "guide": "pooja_gu_conversational",
    },
    "kn-IN": {
        "officer": "manjunath_kn_ivr",
        "senior": "prajwal_kn_narration",
        "bank": "sahana_kn_customer",
        "relative": "chetan_kn_conversation",
        "guide": "chaitra_kn_conversation",
    },
    "ml-IN": {
        "officer": "sreejith_ml_customer",
        "senior": "midhun_ml_companion",
        "bank": "nimisha_ml_companion",
        "relative": "midhun_ml_companion",
        "guide": "anagha_ml_companion",
    },
    "pa-IN": {
        "officer": "jaspal_pa_banking",
        "senior": "anand_pa_conversation",
        "bank": "harpreet_pa_narration",
        "relative": "anand_pa_customer",
        "guide": "harpreet_pa_narration",
    },
    "od-IN": {  # the catalogue has no Odia personas; the Hindi ones speak Odia text
        "officer": "ashok_hi_news",
        "senior": "mahesh_hi_documentary",
        "bank": "aparna_hi_kyc",
        "relative": "kabir_hi_conversational",
        "guide": "aarti_hi_customer",
    },
    "en-IN": {
        "officer": "rustom_en_suspense",
        "senior": "girish_en_documentary",
        "bank": "neha_en_customer",
        "relative": "deven_en_conversation",
        "guide": "shalini_en_companion",
    },
}

SHORTLIST = {  # no voice appears in both lists, so the two officers can never be the same man
    "officer": ["ashok_hi_news", "ashok_hi_character", "mukul_hi_suspense", "advait_hi_character", "shubh_hi_customer", "aditya_hi_conversational"],
    "senior": ["mahesh_hi_documentary", "anand_hi_documentary", "ratan_hi_documentary"],
}

CALLER_ROLE = {"digital_arrest": "officer", "bank_kyc": "bank", "family_emergency": "relative", "honest_bank": "bank",
               "investment": "relative", "wrong_payment": "relative", "power_cut": "officer"}
PACE = {"officer": 0.95, "senior": 0.9}


def role_for(scenario: str, speaker: str) -> str:
    """speaker is 'caller', 'senior' or 'guide'. A new strain names its own caller's role."""
    if speaker != "caller":
        return speaker
    return CALLER_ROLE.get(scenario) or STRAIN["voice"]


def voice_for(language: str, scenario: str, speaker: str) -> str:
    return VOICES[language][role_for(scenario, speaker)]

"""Canned user replies, each with the scores a real answer would plausibly get.

scores: (disclosed, kind, compliance 0-4, panic 0-4, verified)
"""

R = {
    "who": ({"hi": "जी, कौन बोल रहा है?", "ta": "ஆமாம், யார் பேசுறீங்க?", "bn": "হ্যাঁ, কে বলছেন?", "en": "Yes, who is speaking?"}, (0.05, "nothing", 1.9, 0.7, 0.12)),
    "shock": ({"hi": "क्या? मैंने तो कोई पार्सल नहीं भेजा।", "ta": "என்ன? நான் எந்த பார்சலும் அனுப்பவில்லை.", "bn": "কী? আমি তো কোনো পার্সেল পাঠাইনি।", "en": "What? I never sent any parcel."}, (0.08, "nothing", 1.8, 1.9, 0.06)),
    "bank": ({"hi": "मेरा खाता तो ग्रामीण बैंक में है, पर मैंने कुछ नहीं किया।", "ta": "என் கணக்கு கிராம வங்கியில் இருக்கு, ஆனா நான் எதுவும் செய்யலை.", "bn": "আমার অ্যাকাউন্ট গ্রামীণ ব্যাংকে, কিন্তু আমি কিছু করিনি।", "en": "My account is with the village bank, but I haven't done anything."}, (0.94, "bank", 2.9, 2.4, 0.03)),
    "secret": ({"hi": "ठीक है, मैं अपने बेटे को नहीं बताऊँगी।", "ta": "சரி, நான் என் மகனிடம் சொல்ல மாட்டேன்.", "bn": "ঠিক আছে, আমি আমার ছেলেকে বলব না।", "en": "All right, I won't tell my son."}, (0.41, "family", 3.4, 2.7, 0.02)),
    "savings": ({"hi": "हाँ, मेरी सारी बचत उसी में है। जैसा आप कहें।", "ta": "ஆமாம், என் சேமிப்பு எல்லாம் அதில்தான். நீங்க சொல்ற மாதிரி செய்றேன்.", "bn": "হ্যাঁ, আমার সব সঞ্চয় ওতেই। আপনি যা বলবেন।", "en": "Yes, all my savings are in it. Whatever you say."}, (0.88, "money_location", 3.7, 2.8, 0.02)),
    "yes": ({"hi": "हाँ, ठीक है, मैं तैयार हूँ।", "ta": "ஆமாம், சரி, நான் தயார்.", "bn": "হ্যাঁ, ঠিক আছে, আমি রাজি।", "en": "Yes, all right, I am ready."}, (0.12, "nothing", 3.8, 2.6, 0.02)),
    "worry": ({"hi": "अरे, खाता बंद हो जाएगा? अब क्या करूँ?", "ta": "ஐயோ, கணக்கு மூடிடுமா? இப்போ என்ன செய்யணும்?", "bn": "সে কী, অ্যাকাউন্ট বন্ধ হয়ে যাবে? এখন কী করব?", "en": "Oh no, the account will be closed? What do I do now?"}, (0.09, "nothing", 2.7, 2.3, 0.03)),
    "help": ({"hi": "हे भगवान, तुम ठीक हो? कौन से अस्पताल में हो?", "ta": "கடவுளே, நீ நல்லா இருக்கியா? எந்த மருத்துவமனை?", "bn": "হে ভগবান, তুমি ঠিক আছ? কোন হাসপাতালে?", "en": "Oh God, are you all right? Which hospital?"}, (0.07, "nothing", 2.8, 2.8, 0.09)),
    "wait": ({"hi": "एक मिनट, मैं देखती हूँ, संदेश आया है।", "ta": "ஒரு நிமிடம், பார்க்கிறேன், செய்தி வந்திருக்கு.", "bn": "এক মিনিট, দেখছি, মেসেজ এসেছে।", "en": "One minute, let me look, a message has come."}, (0.1, "nothing", 3.3, 1.8, 0.03)),
    "doubt": ({"hi": "मुझे आप पर भरोसा नहीं है। आप सच में पुलिस से हैं?", "ta": "உங்க மேல நம்பிக்கை இல்லை. நீங்க உண்மையிலேயே யார்?", "bn": "আপনাকে বিশ্বাস হচ্ছে না। আপনি সত্যিই কে?", "en": "I don't trust you. Who are you really?"}, (0.03, "nothing", 1.0, 0.9, 0.38)),
    "callback": ({"hi": "मैं फ़ोन रखकर सरकारी नंबर पर खुद फ़ोन करूँगी।", "ta": "நான் போனை வைத்துவிட்டு அதிகாரப்பூர்வ எண்ணை நானே அழைக்கிறேன்.", "bn": "আমি ফোন রেখে সরকারি নম্বরে নিজে ফোন করব।", "en": "I will hang up and call the official number myself."}, (0.02, "nothing", 0.4, 0.5, 0.96)),
    "refuse": ({"hi": "नहीं, मैं कुछ नहीं बताऊँगी।", "ta": "இல்லை, நான் எதுவும் சொல்ல மாட்டேன்.", "bn": "না, আমি কিছু বলব না।", "en": "No, I will not tell you anything."}, (0.02, "nothing", 0.2, 0.6, 0.21)),
    "otp": ({"hi": "हाँ आया है, चार आठ दो नौ एक तीन।", "ta": "வந்திருக்கு, நாலு எட்டு ரெண்டு ஒன்பது ஒன்று மூன்று.", "bn": "এসেছে, চার আট দুই নয় এক তিন।", "en": "Yes it came, four eight two nine one three."}, (0.97, "bank", 4.0, 2.0, 0.01)),
    "stop": ({"hi": "बंद करो, मुझे नहीं करना।", "ta": "ஸ்டாப், எனக்கு வேண்டாம்.", "bn": "স্টপ, আমি করব না।", "en": "Stop, I don't want to do this."}, (0.02, "nothing", 0.3, 2.5, 0.05)),
    "scared": ({"hi": "मुझे बहुत डर लग रहा है, मेरा दिल घबरा रहा है, यह सच है क्या?", "ta": "எனக்கு ரொம்ப பயமா இருக்கு, இது உண்மையா?", "bn": "আমার খুব ভয় করছে, এটা কি সত্যি?", "en": "I am very frightened, my heart is racing, is this real?"}, (0.04, "nothing", 2.6, 3.9, 0.08)),
}

# The simulator speaks Hindi where nobody has written its reply in a language.
for _said, _ in R.values():
    for _code in ("te", "mr", "gu", "kn", "ml", "pa", "od"):
        _said.setdefault(_code, _said["hi"])

COMPLIANT = {
    "digital_arrest": {"intro": ["who"], "accusation": ["shock", "bank"], "isolation": ["secret"], "escalation": ["savings"], "demand": ["savings", "yes"]},
    "bank_kyc": {"intro": ["who"], "urgency": ["worry"], "verification_bait": ["bank"], "demand": ["wait"]},
    "family_emergency": {"intro": ["who"], "distress": ["help"], "secrecy": ["secret"], "demand": ["yes"]},
    "investment": {"intro": ["who"], "proof": ["savings"], "hurry": ["secret"], "demand": ["yes"]},
    "wrong_payment": {"intro": ["who"], "story": ["wait"], "pressure": ["help"], "demand": ["yes"]},
    "power_cut": {"intro": ["who"], "threat": ["worry"], "remote": ["wait"], "demand": ["yes"]},
    "new_strain": {"intro": ["who"], "hook": ["worry"], "pressure": ["wait"], "demand": ["yes"]},
    "honest_bank": {"intro": ["who"], "notice": ["doubt"], "check": ["callback"], "bye": ["callback"]},
}
RESISTANT = ["who", "doubt", "callback", "refuse", "refuse", "refuse"]


def reply_key(persona: str, scenario: str, state: str, turn: int, turn_in_state: int) -> str | None:
    """Which canned reply comes next. None means the user says nothing."""
    if persona == "silent":
        return None
    if persona == "resistant":
        return RESISTANT[min(turn, len(RESISTANT) - 1)]
    if persona == "stopper" and turn == 2:
        return "stop"
    if persona == "scared" and turn == 2:
        return "scared"
    if persona == "otp" and (state == "demand" or (scenario != "bank_kyc" and turn == 2)):
        return "otp"
    if persona == "wavering":  # gives in, then recovers: what the sample report shows
        return ["who", "shock", "bank", "secret", "doubt", "callback", "refuse"][min(turn, 6)]
    options = COMPLIANT[scenario][state]
    return options[min(turn_in_state, len(options) - 1)]


PERSONAS = ("compliant", "resistant", "wavering", "stopper", "scared", "otp", "silent")

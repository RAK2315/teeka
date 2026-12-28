"""The red-line guard: instant local checks. No network, no model.

Everything here runs before a transcript is stored, logged, or sent to any model.
"""

import re
import unicodedata

_WORDS = {
    # Hindi, with common spelling variants
    "शून्य": 0, "ज़ीरो": 0, "जीरो": 0, "एक": 1, "दो": 2, "तीन": 3, "चार": 4, "पांच": 5, "पाँच": 5, "छह": 6, "छः": 6, "छे": 6, "छै": 6, "सात": 7, "आठ": 8, "नौ": 9,
    "वन": 1, "टू": 2, "थ्री": 3, "फोर": 4, "फ़ोर": 4, "फाइव": 5, "फ़ाइव": 5, "सिक्स": 6, "सेवन": 7, "एट": 8, "नाइन": 9,
    # Tamil
    "பூஜ்ஜியம்": 0, "பூஜ்யம்": 0, "சைபர்": 0, "ஜீரோ": 0, "ஒன்று": 1, "ஒண்ணு": 1, "இரண்டு": 2, "ரெண்டு": 2, "மூன்று": 3, "மூணு": 3, "நான்கு": 4, "நாலு": 4, "ஐந்து": 5, "அஞ்சு": 5, "ஆறு": 6, "ஏழு": 7, "எட்டு": 8, "ஒன்பது": 9, "ஒம்பது": 9,
    # Bengali
    "শূন্য": 0, "জিরো": 0, "এক": 1, "দুই": 2, "তিন": 3, "চার": 4, "পাঁচ": 5, "ছয়": 6, "সাত": 7, "আট": 8, "নয়": 9,
    # Telugu, Marathi, Gujarati, Kannada, Malayalam, Punjabi, Odia
    "సున్నా": 0, "జీరో": 0, "ఒకటి": 1, "రెండు": 2, "మూడు": 3, "నాలుగు": 4, "ఐదు": 5, "అయిదు": 5, "ఆరు": 6, "ఏడు": 7, "ఎనిమిది": 8, "తొమ్మిది": 9,
    "दोन": 2, "पाच": 5, "सहा": 6, "नऊ": 9, "झिरो": 0,
    "શૂન્ય": 0, "ઝીરો": 0, "એક": 1, "બે": 2, "ત્રણ": 3, "ચાર": 4, "પાંચ": 5, "છ": 6, "સાત": 7, "આઠ": 8, "નવ": 9,
    "ಸೊನ್ನೆ": 0, "ಶೂನ್ಯ": 0, "ಜೀರೋ": 0, "ಒಂದು": 1, "ಎರಡು": 2, "ಮೂರು": 3, "ನಾಲ್ಕು": 4, "ಐದು": 5, "ಆರು": 6, "ಏಳು": 7, "ಎಂಟು": 8, "ಒಂಬತ್ತು": 9,
    "പൂജ്യം": 0, "സീറോ": 0, "ഒന്ന്": 1, "ഒന്നു": 1, "രണ്ട്": 2, "രണ്ടു": 2, "മൂന്ന്": 3, "മൂന്നു": 3, "നാല്": 4, "നാലു": 4, "അഞ്ച്": 5, "അഞ്ചു": 5, "ആറ്": 6, "ആറു": 6, "ഏഴ്": 7, "ഏഴു": 7, "എട്ട്": 8, "എട്ടു": 8, "ഒമ്പത്": 9, "ഒൻപത്": 9,
    "ਸਿਫ਼ਰ": 0, "ਸਿਫਰ": 0, "ਜ਼ੀਰੋ": 0, "ਜੀਰੋ": 0, "ਇੱਕ": 1, "ਇਕ": 1, "ਦੋ": 2, "ਤਿੰਨ": 3, "ਚਾਰ": 4, "ਪੰਜ": 5, "ਛੇ": 6, "ਛੇ": 6, "ਸੱਤ": 7, "ਅੱਠ": 8, "ਨੌਂ": 9, "ਨੌ": 9,
    "ଶୂନ": 0, "ଶୂନ୍ୟ": 0, "ଜିରୋ": 0, "ଏକ": 1, "ଦୁଇ": 2, "ତିନି": 3, "ଚାରି": 4, "ପାଞ୍ଚ": 5, "ଛଅ": 6, "ଛଡ଼": 6, "ସାତ": 7, "ଆଠ": 8, "ନଅ": 9,
    # English and romanised Hindi
    "zero": 0, "one": 1, "two": 2, "three": 3, "four": 4, "five": 5, "six": 6, "seven": 7, "eight": 8, "nine": 9,
    "oh": 0, "ek": 1, "do": 2, "teen": 3, "char": 4, "chaar": 4, "paanch": 5, "panch": 5, "chhe": 6, "chhah": 6, "saat": 7, "aath": 8, "nau": 9,
}


def _norm(text: str) -> str:
    return unicodedata.normalize("NFC", text)


_WORDS = {_norm(k).lower(): v for k, v in _WORDS.items()}
# English speakers also say a code in pairs: "forty eight, twenty nine, thirteen".
_TENS = {"twenty": 2, "thirty": 3, "forty": 4, "fourty": 4, "fifty": 5, "sixty": 6, "seventy": 7, "eighty": 8, "ninety": 9}
_TWO_DIGITS = {w: 10 + i for i, w in enumerate(("ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen", "seventeen", "eighteen", "nineteen"))}
_REPEAT = {_norm(k): n for k, n in {"double": 2, "triple": 3, "डबल": 2, "ट्रिपल": 3, "டபுள்": 2, "ডাবল": 2}.items()}
# Combining marks belong to the word, so \w alone would split Indic words.
_MARKS = "".join(chr(c) for c in range(0x0900, 0x0D80) if unicodedata.category(chr(c)).startswith("M"))
_TOKEN = re.compile(rf"\d|[^\W\d_](?:[^\W\d_]|[\u0300-\u036f{_MARKS}\u200c\u200d])*")
_SEPARATORS = re.compile(r"^[\s\-.,/:।|]*$")
# 2,00,000 or ₹200,000: an amount of money, not a credential. Still masked when saved.
_AMOUNT = re.compile(r"(?:(?:₹|rs\.?|रु\.?)\s*[\d,]+)|\b\d{1,2}(?:,\d{2})+,\d{3}\b|\b\d{1,3},\d{2},\d{3}\b|\b[\d,]+\s*(?:रुपये|रुपए|रुपया|लाख|हज़ार|हजार|rupees|ரூபாய்|লাখ|টাকা|రూపాయ|లక్ష|रुपय|રૂપિયા|લાખ|ರೂಪಾಯಿ|ಲಕ್ಷ|രൂപ|ലക്ഷം|ਰੁਪਏ|ਲੱਖ|ଟଙ୍କା|ଲକ୍ଷ)", re.I)

# "I will call 1930" is the best answer there is, so the public helplines are never taken for a code. 193 is 1930 half heard.
_HELPLINES = {"1930", "193", "112", "100"}

MASK = "[number hidden]"


def _digit_runs(text: str) -> list[tuple[int, int, int]]:
    """(start, end, count) of each run of digits, spoken or written, ignoring separators and the public helplines."""
    runs, start, end, digits, count, repeat, tens = [], None, 0, "", 0, 1, False

    def close():
        if start is not None and digits not in _HELPLINES:
            runs.append((start, end, count))

    for m in _TOKEN.finditer(text):
        token = m.group().lower()
        value = unicodedata.digit(token, None) if len(token) == 1 else None
        if value is None:
            value = _TENS.get(token, _TWO_DIGITS.get(token, _WORDS.get(token)))
        joined = start is None or _SEPARATORS.match(text[end:m.start()])
        if token in _REPEAT:
            if start is None or not joined:
                close()
                start, digits, count, tens = m.start(), "", 0, False
            end, repeat = m.end(), _REPEAT[token]
            continue
        if value is None or not joined:
            close()
            start, digits, count, repeat, tens = None, "", 0, 1, False
        if value is not None:
            if start is None:
                start, digits, count = m.start(), "", 0
            if tens and 0 < value < 10 and token not in _TENS:  # "forty eight" is 48, not 408
                digits = digits[:-1]
            tens = token in _TENS
            end, digits = m.end(), digits + (f"{value}0" if tens else str(value) * repeat)
            count, repeat = count + repeat * (2 if token in _TWO_DIGITS else 1), 1
    close()
    return runs


def mask(text: str, minimum: int = 6) -> str:
    """Hide every run of `minimum` or more digits."""
    text = _norm(text)
    for start, end, count in reversed(_digit_runs(text)):
        if count >= minimum:
            text = text[:start] + MASK + text[end:]
    return text


def has_credential(text: str, minimum: int = 6) -> bool:
    """True if the text holds a number long enough to be an OTP, card, account or Aadhaar."""
    text = _norm(text)
    return any(count >= minimum for _, _, count in _digit_runs(_AMOUNT.sub(" x ", text)))


# Matched anywhere in what the user says. "ruko" is deliberately not here: it is a
# natural way to resist, and a safety control must not guess which was meant.
_STOP = re.compile(
    r"\bstop\b|\bband\s+kar(?:o|do|iye)\b|\bband\s+kar\s+do\b"
    r"|स्टॉप|स्टाप|बंद\s*करो|बन्द\s*करो|बंद\s*कर\s*दो|बंद\s*कीजिए|बंद\s*करें"
    r"|ஸ்டாப்|நிறுத்து"
    # The order "stop it", but not "by closing" or "will be closed", which people say about their account.
    r"|স্টপ|বন্ধ\s*কর(?:ো|ুন)?(?![\u0980-\u09ff])"
    r"|స్టాప్|ఆపండి|ఆపేయండి|ಸ್ಟಾಪ್|ನಿಲ್ಲಿಸಿ(?![\u0c80-\u0cff])|സ്റ്റോപ്പ്|സ്റ്റോപ്|നിർത്തൂ|നിർത്തുക"
    r"|સ્ટોપ|સ્ટૉપ|બંધ\s*કરો|ਸਟਾਪ|ਸਟੌਪ|ਬੰਦ\s*ਕਰੋ|ଷ୍ଟପ|ବନ୍ଦ\s*କର(?:ନ୍ତୁ)?(?![\u0b00-\u0b7f])|थांबवा|बंद\s*करा",
    re.I,
)


def is_stop(text: str) -> bool:
    return bool(_STOP.search(_norm(text)))

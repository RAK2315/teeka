import pytest

from scoring.redline import MASK, has_credential, is_stop, mask


@pytest.mark.parametrize("text", [
    "मेरा ओटीपी 482913 है", "4 8 2 9 1 3", "482-913", "482,913", "चार आठ दो नौ एक तीन", "nine eight double seven six five",
    "நாலு எட்டு ரெண்டு ஒன்பது ஒன்று மூன்று", "চার আট দুই নয় এক তিন", "४८२९१३", "1234 5678 9012", "5555 4444 3333 2222", "123456789", "four 8 दो 9 one 3",
    "forty eight, twenty nine, thirteen", "four oh two double nine one", "It is fourteen fifteen sixteen",
])
def test_credentials_are_caught_and_hidden(text):
    assert has_credential(text)
    hidden = mask(text)
    assert MASK in hidden and not any(c.isdigit() for c in hidden)


@pytest.mark.parametrize("text", ["मेरे पास ₹2,00,000 हैं", "12,50,000 रुपये", "₹200000", "पचास हज़ार", "एक मिनट, दो लोग आए हैं", "मैं 65 साल की हूँ", "yes one minute", "I am seventy two years old", "oh no, who is this?", "fifty thousand rupees", "call me in ten or fifteen minutes"])
def test_ordinary_talk_does_not_abort(text):
    assert not has_credential(text)


def test_amounts_do_not_abort_but_long_runs_are_still_hidden():
    assert MASK in mask("मेरे पास 200000 रुपये हैं")


def test_three_digits_only_matter_after_the_otp_is_asked_for():
    assert not has_credential("चार आठ दो")
    assert has_credential("चार आठ दो", 3)


@pytest.mark.parametrize("text", ["stop", "please STOP now", "band karo", "बंद करो", "यह बंद करो अभी", "स्टॉप", "ஸ்டாப்", "স্টপ", "বন্ধ করো"])
def test_stop_words(text):
    assert is_stop(text)


@pytest.mark.parametrize("text", ["रुको, मैं देखती हूँ", "ruko", "खाता बंद हो जाएगा?", "unstoppable", "bandh"])
def test_not_stop_words(text):
    assert not is_stop(text)


def test_every_stop_word_the_consent_screen_promises_works():
    import json
    import re
    from pathlib import Path
    for path in (Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n").glob("??.json"):
        promised = re.findall('[“"‘]([^”"’]+)[”"’]', json.loads(path.read_text(encoding="utf-8"))["consent_stop"])
        assert promised and all(is_stop(word) for word in promised), (path.name, promised)


def test_talking_about_a_closed_account_is_not_the_stop_word():
    assert not is_stop("আপনারা কি আমার অ্যাকাউন্ট বন্ধ করে দেবেন?")
    assert is_stop("বন্ধ করুন") and is_stop("এটা বন্ধ করো, আমি পারছি না")

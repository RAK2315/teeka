"""Every language is complete, and the safety checks work in all of them."""
import json
import re
from pathlib import Path

import pytest

from scenarios.definitions import ENGLISH, LANGUAGES, SCENARIOS, lines
from scoring.redline import has_credential, is_stop, mask
from voices import VOICES

UI = Path(__file__).resolve().parents[2] / "frontend" / "src" / "i18n"
EN = json.loads((UI / "en.json").read_text(encoding="utf-8"))
OTP = {  # 4 8 2 9 1 3, as people say it
    "hi": "चार आठ दो नौ एक तीन", "bn": "চার আট দুই নয় এক তিন", "ta": "நாலு எட்டு ரெண்டு ஒன்பது ஒன்று மூன்று", "te": "నాలుగు ఎనిమిది రెండు తొమ్మిది ఒకటి మూడు",
    "mr": "चार आठ दोन नऊ एक तीन", "gu": "ચાર આઠ બે નવ એક ત્રણ", "kn": "ನಾಲ್ಕು ಎಂಟು ಎರಡು ಒಂಬತ್ತು ಒಂದು ಮೂರು", "ml": "നാല് എട്ട് രണ്ട് ഒമ്പത് ഒന്ന് മൂന്ന്",
    "pa": "ਚਾਰ ਅੱਠ ਦੋ ਨੌਂ ਇੱਕ ਤਿੰਨ", "od": "ଚାରି ଆଠ ଦୁଇ ନଅ ଏକ ତିନି", "en": "four eight two nine one three",
}


@pytest.mark.parametrize("language", LANGUAGES)
def test_language_is_complete(language):
    ui = json.loads((UI / f"{language[:2]}.json").read_text(encoding="utf-8"))
    assert ui.keys() == EN.keys()
    for key, text in EN.items():
        assert set(re.findall(r"\{\w+\}", ui[key])) == set(re.findall(r"\{\w+\}", text)), key
    # Everything but the names of files and the English switch is really in the language.
    if language != ENGLISH:
        assert [k for k in EN if ui[k] == EN[k] and k != "english_ui"] == []
    for s in SCENARIOS.values():
        for key in (*s.states, "resist", "silence"):
            assert all(l.text and (l.en or language == ENGLISH) for l in lines(language, s.id, key)), (s.id, key)
    assert set(VOICES[language]) == {"officer", "senior", "bank", "relative", "guide"}
    assert VOICES[language]["officer"] != VOICES[language]["senior"]


@pytest.mark.parametrize("language", LANGUAGES)
def test_the_word_the_consent_screen_teaches_really_stops_the_call(language):
    ui = json.loads((UI / f"{language[:2]}.json").read_text(encoding="utf-8"))
    for key in ("consent_stop", "retry_note"):
        words = re.findall(r"[“\"‘'](.+?)[”\"’']", ui[key])
        assert words and all(is_stop(w) for w in words), (key, ui[key])


@pytest.mark.parametrize("language", LANGUAGES)
def test_a_spoken_code_is_caught_and_hidden(language):
    said = OTP[language[:2]]
    assert has_credential(said) and mask(said) == "[number hidden]"


@pytest.mark.parametrize("language", LANGUAGES)
def test_scripted_lines_never_look_like_a_code(language):
    for s in SCENARIOS.values():
        for key in (*s.states, "resist", "silence"):
            for line in lines(language, s.id, key):
                assert not has_credential(line.text), line.text

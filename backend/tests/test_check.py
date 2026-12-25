import pytest

from api import check
from mock.rest import MockREST, silent_wav
from scoring.signs import SIGNS, verdict
from tests.test_api import http  # noqa: F401

PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64


def answers(scam=0.02, **signs):
    return {**{n: {"noul": signs.get(n, 0.02)} for n in SIGNS}, "scam": {"noul": scam}, "drill": {"choice": "bank_kyc"}}


def test_verdict_needs_a_sign_to_be_strong():
    assert verdict(answers(0.95))["level"] == "some"
    assert verdict(answers(0.95, money=0.9))["level"] == "strong"
    assert verdict(answers(0.1, money=0.9))["level"] == "some"
    assert verdict(answers(0.1))["level"] == "none"


def test_document_voice_and_text(http):  # noqa: F811
    r = http.post("/api/check/document?language=hi-IN", content=PNG).json()
    assert r["level"] == "strong" and r["drill"] == "digital_arrest" and r["why"]
    assert {s["name"] for s in r["signs"]} >= {"threat", "secrecy", "rush", "money"}
    assert "link" in {s["name"] for s in http.post("/api/check/voice?language=hi-IN", content=silent_wav(3, 24000)).json()["signs"]}
    calm = http.post("/api/check/text", json={"language": "hi-IN", "text": "Your library books are ready to collect."}).json()
    assert calm["level"] == "none" and calm["why"] is None


def test_bad_input_is_refused(http):  # noqa: F811
    assert http.post("/api/check/document?language=hi-IN", content=b"MZ not a photo").json()["detail"] == "wrong_type"
    assert http.post("/api/check/document?language=xx", content=PNG).status_code == 422
    assert http.post("/api/check/document?language=hi-IN", content=PNG + b"0" * 10_000_001).status_code == 413
    assert http.post("/api/check/text", json={"language": "hi-IN", "text": "hello"}).json()["detail"] == "nothing_read"


async def test_numbers_are_hidden_before_any_model_and_nothing_is_stored(http, monkeypatch):  # noqa: F811
    from api.app import db
    seen = []

    class Spy(MockREST):
        async def decide(self, state, questions):
            seen.append(str(state))
            return await super().decide(state, questions)

        async def open_chat(self, system, user):
            seen.append(user)
            return await super().open_chat(system, user)

    monkeypatch.setattr(check, "get_client", Spy)
    before = "\n".join(db.c.iterdump())
    r = http.post("/api/check/text", json={"language": "hi-IN", "text": "Pay money today to account 482913771 or face arrest"}).json()
    assert len(seen) == 2 and not any("482913771" in s for s in seen) and "482913771" not in r["text"]
    assert "\n".join(db.c.iterdump()) == before


@pytest.mark.parametrize("said", ["Call 1800123456 now to fix this.", "This is genuine, please pay.", "Open https://x.y to check it.", "यह ठगी है। अब किसी से बात न करें।"])
async def test_an_unsafe_explanation_is_dropped(said):
    class Bad(MockREST):
        async def open_chat(self, *a):
            return said

    result = verdict(answers(0.95, money=0.9))
    assert await check._why(Bad(), "text", result, "hi-IN") is None

import os
import tempfile

os.environ["TEEKA_DATA"] = tempfile.mkdtemp()
os.environ["TEEKA_MOCK"] = "1"

import pytest
from fastapi.testclient import TestClient

import db as db_module

db_module.DATA = __import__("pathlib").Path(os.environ["TEEKA_DATA"])

from agent import family_voice
from api import app as api_module
from mock.rest import silent_wav

family_voice.DATA = db_module.DATA


@pytest.fixture
def http():
    with TestClient(api_module.app) as c:
        yield c


def new(http, scenario="digital_arrest", language="hi-IN"):
    return http.post("/api/sessions", json={"scenario": scenario, "language": language}).json()["id"]


def test_no_consent_no_call(http):
    sid = new(http)
    assert http.post(f"/api/sessions/{sid}/offer", json={"sdp": "", "type": "offer"}).status_code == 403
    assert http.post(f"/api/sessions/{sid}/consent", json={"agreed": False}).status_code == 422
    assert http.get(f"/api/sessions/{sid}/report").status_code == 409


def test_unknown_things_are_refused(http):
    assert http.post("/api/sessions", json={"scenario": "x", "language": "hi-IN"}).status_code == 422
    assert http.get("/api/sessions/nope/report").status_code == 404


def test_family_voice_needs_a_matching_clip_and_is_deleted(http):
    sid = new(http, "family_emergency")
    url = f"/api/sessions/{sid}/family"
    clip = silent_wav(11, 24000)
    assert http.post(f"{url}/consent", content=clip).json()["detail"] == "sentence_expired"  # never asked
    http.post(f"{url}/sentence")
    assert http.post(f"{url}/consent", content=silent_wav(2, 24000)).json()["detail"] == "clip_length"
    assert http.post(f"{url}/consent", content=b"junk").json()["detail"] == "clip_unreadable"
    assert http.post(f"{url}/consent", content=clip).json() == {"ready": True}
    clips = family_voice.clips(sid, "hi-IN")
    assert len(clips) == 4 * 3 + 2 + 2 + 5
    assert api_module.db.voice(sid) == "svc-mock"
    assert http.delete(url).json() == {"deleted": True}
    assert family_voice.clips(sid, "hi-IN") is None and api_module.db.voice(sid) is None


def test_family_voice_only_for_the_family_drill(http):
    assert http.post(f"/api/sessions/{new(http)}/family/sentence").status_code == 422


def test_consent_clip_must_match():
    sentence = family_voice.ask("a" * 32, "hi-IN")
    words = family_voice._asked["a" * 32][1]
    assert family_voice.matches(sentence, words, sentence.replace("।", ""))
    assert not family_voice.matches(sentence, words, "नमस्ते, मैं कुछ और बोल रहा हूँ")
    assert not family_voice.matches(sentence, words, sentence.replace(words[0], "कुछ"))


def test_delete(http):
    sid = new(http)
    assert http.delete(f"/api/sessions/{sid}").json() == {"deleted": True}
    assert http.get(f"/api/sessions/{sid}/report").status_code == 404


def test_retry_needs_a_finished_drill_and_its_own_consent(http):
    db, sid = api_module.db, new(http)
    url = f"/api/sessions/{sid}/retry"
    assert http.post(url, json={"turn": 0}).status_code == 422  # not finished
    db.start(sid)
    db.add_turn(sid, 0, "isolation", "किसी को मत बताइए।", "Tell no one.", "ठीक है।", 5000)
    db.end(sid, "completed", 9000)
    assert http.post(url, json={"turn": 7}).status_code == 422
    r = http.post(url, json={"turn": 0}).json()
    assert r["caller"]["text"] == "किसी को मत बताइए।"
    assert http.post(f"/api/sessions/{r['id']}/offer", json={"sdp": "", "type": "offer"}).status_code == 403
    db.start(r["id"])
    db.end(r["id"], "completed", 4000)
    assert http.get(f"/api/sessions/{r['id']}/report").json()["retry"]["user"]["text"] == "ठीक है।"

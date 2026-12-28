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
from api import limits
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


@pytest.fixture
def hosted(http, monkeypatch):
    monkeypatch.setenv("TEEKA_PUBLIC", "1")
    monkeypatch.setenv("TEEKA_ORIGINS", "https://teeka.example")
    monkeypatch.setenv("TEEKA_JUDGE_CODE", "let-me-in")
    limits._used.clear(), limits._tickets.clear()
    yield http
    limits._used.clear(), limits._tickets.clear()


def agree(http, **headers):
    """Agree to a call and answer it."""
    sid = new(http)
    r = http.post(f"/api/sessions/{sid}/consent", json={"agreed": True}, headers=headers)
    limits.answer(sid)
    return r


def test_a_hosted_copy_limits_each_visitor_but_not_the_judges(hosted):
    me = {"cf-connecting-ip": "1.1.1.1"}
    assert [agree(hosted, **me).status_code for _ in range(limits.PER_VISITOR["drill"])] == [200] * limits.PER_VISITOR["drill"]
    assert agree(hosted, **me).status_code == 429
    assert agree(hosted, **{"cf-connecting-ip": "2.2.2.2"}).status_code == 200
    assert agree(hosted, **me, **{"x-teeka-judge": "let-me-in"}).status_code == 200
    assert agree(hosted, **me, **{"x-teeka-judge": "guess"}).status_code == 429


def test_a_call_nobody_answered_does_not_count(hosted):
    me = {"cf-connecting-ip": "4.4.4.4"}
    sids = []
    for _ in range(limits.PER_VISITOR["drill"] + 5):
        sids.append(new(hosted))
        assert hosted.post(f"/api/sessions/{sids[-1]}/consent", json={"agreed": True}, headers=me).status_code == 200
    assert limits._used["drill", "4.4.4.4"] == limits._used["drill", "all"] == 1
    limits.answer(sids[0])  # going back to an earlier one counts it again
    assert limits._used["drill", "4.4.4.4"] == 2


def test_a_call_nobody_answered_stops_counting_when_it_is_forgotten(hosted):
    sid = new(hosted)
    assert hosted.post(f"/api/sessions/{sid}/consent", json={"agreed": True}, headers={"cf-connecting-ip": "6.6.6.6"}).status_code == 200
    assert limits._used["drill", "all"] == 1
    limits.forget(sid)
    assert limits._used["drill", "all"] == limits._used["drill", "6.6.6.6"] == 0


def test_yesterdays_calls_do_not_change_todays_count(hosted):
    assert agree(hosted, **{"cf-connecting-ip": "7.7.7.7"}).status_code == 200
    sid = next(iter(limits._tickets))
    limits._tickets[sid]["day"] = "yesterday"
    limits.finish(sid, false_start=True)
    assert limits._used["drill", "all"] == 1


def test_a_false_start_is_given_back_but_not_for_ever(hosted):
    me, used = {"cf-connecting-ip": "5.5.5.5"}, []
    for _ in range(limits.FALSE_STARTS + 2):
        sid = new(hosted)
        hosted.post(f"/api/sessions/{sid}/consent", json={"agreed": True}, headers=me)
        limits.answer(sid)
        limits.finish(sid, false_start=True)
        used.append(limits._used["drill", "5.5.5.5"])
    assert used == [0] * limits.FALSE_STARTS + [1, 2]


def test_what_is_a_false_start(http):
    db, sid = api_module.db, new(http)
    db.end(sid, "hung_up", 2_000)
    assert api_module._false_start(sid)
    db.add_turn(sid, 0, "intro", "a", "a", "b", 1_000)
    assert not api_module._false_start(sid)  # the person had spoken
    silent = new(http)
    db.end(silent, "timeout", 60_000)
    assert not api_module._false_start(silent)  # a minute of silence is still a call


def test_a_hosted_copy_has_a_daily_total(hosted, monkeypatch):
    monkeypatch.setitem(limits.PER_DAY, "drill", 3)
    codes = [agree(hosted, **{"cf-connecting-ip": f"3.3.3.{i}"}).status_code for i in range(4)]
    assert codes == [200, 200, 200, 429]


def test_a_hosted_copy_never_clones_a_voice(hosted):
    assert hosted.post(f"/api/sessions/{new(hosted, 'family_emergency')}/family/sentence").status_code == 403


def test_the_socket_needs_consent_and_our_own_site(hosted):
    from starlette.websockets import WebSocketDisconnect
    for origin, code in (("https://elsewhere.example", 4403), ("https://teeka.example", 4403)):
        with pytest.raises(WebSocketDisconnect) as closed:
            with hosted.websocket_connect(f"/api/sessions/{new(hosted)}/ws", headers={"origin": origin}):
                pass
        assert closed.value.code == code


def test_old_transcripts_can_be_found_and_deleted(http):
    sid = new(http)
    api_module.db.c.execute("UPDATE sessions SET created_at = created_at - 4000 WHERE id=?", (sid,))
    assert sid in api_module.db.older_than(3600) and new(http) not in api_module.db.older_than(3600)


def test_a_mystery_call_does_not_say_which_it_is(http):
    assert http.post("/api/sessions", json={"scenario": "honest_bank", "language": "hi-IN"}).status_code == 422
    answers = [http.post("/api/sessions", json={"scenario": "mystery", "language": "hi-IN"}).json() for _ in range(30)]
    assert all(set(a) == {"id"} for a in answers)
    assert {api_module.db.session(a["id"])["scenario"] for a in answers} == {"bank_kyc", "honest_bank"}


def test_uptime_monitors_can_check_the_server(http):
    assert http.head("/api/config").status_code == 200

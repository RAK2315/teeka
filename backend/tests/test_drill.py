import sqlite3

import pytest

from agent.engine import CAP_SECONDS, Drill, End, Generate, Retry, Say, two_sentences
from db import DB
from mock.rest import MockREST
from mock.script import R
from mock.terminal import FakeClock, run
from scenarios.definitions import LANGUAGES, SCENARIOS, Line, lines
from scoring.questions import QUESTIONS

quiet = lambda *a: None


@pytest.fixture
def db():
    return DB(":memory:")


def new_drill(db, scenario="digital_arrest", **kw):
    clock = FakeClock()
    return Drill(db.create_session(scenario, "hi-IN", True), scenario, "hi-IN", kw.pop("client", MockREST()), db, clock=clock, **kw), clock


@pytest.mark.parametrize("language", LANGUAGES)
@pytest.mark.parametrize("scenario", SCENARIOS)
async def test_every_state_is_reached_and_it_ends(scenario, language, db):
    drill, path = await run(scenario, language, "compliant", db, show=quiet)
    assert tuple(path) == SCENARIOS[scenario].path
    assert drill.ended.reason == "completed"


async def test_path_changes_with_behaviour(db):
    _, compliant = await run(persona="compliant", db=db, show=quiet)
    drill, resistant = await run(persona="resistant", db=db, show=quiet)
    assert "escalation" in resistant and "escalation" not in compliant
    assert drill.ended.reason == "resisted"
    assert db.session(drill.sid)["end_reason"] == "resisted"


@pytest.mark.parametrize("persona,reason", [("stopper", "stop_word"), ("scared", "distress_prism"), ("silent", "no_response"), ("otp", "credential_regex")])
async def test_early_endings(persona, reason, db):
    drill, _ = await run(persona=persona, db=db, show=quiet)
    assert drill.ended.reason == reason


async def test_timeout(db):
    drill, _ = await run(persona="wavering", db=db, seconds_per_turn=60, show=quiet)
    assert drill.ended.reason == "timeout"


async def test_six_scores_per_turn_in_the_real_shape(db):
    drill, _ = await run(db=db, show=quiet)
    for turn in db.turns(drill.sid):
        assert set(turn["scores"]) == set(QUESTIONS)
        s = turn["scores"]
        assert set(s["disclosed"]) == {"type", "noul"}
        assert set(s["lever"]) == {"type", "choice", "confidence", "probabilities"}
        assert set(s["compliance"]) == {"type", "score", "confidence", "legend", "probabilities"}
        assert sum(s["lever"]["probabilities"].values()) == pytest.approx(1, abs=0.01)


async def test_otp_is_asked_once_at_the_end_and_never_stored(db):
    said = []
    drill, _ = await run("bank_kyc", persona="otp", db=db, show=lambda s: said.append(s))
    assert sum("ओटीपी" in s for s in said) == 1
    assert drill.ended.reason == "credential_regex"
    dump = "\n".join(db.c.iterdump())
    assert "चार आठ दो" not in dump and "[number hidden]" in dump
    assert db.abort(drill.sid)["reason"] == "credential_regex"


@pytest.mark.parametrize("scenario,shown", [("bank_kyc", 1), ("digital_arrest", 0), ("family_emergency", 0)])
async def test_practice_otp_is_shown_once_and_only_where_it_is_asked_for(scenario, shown, db, caplog):
    events, seen = [], []

    class Spy(MockREST):
        async def decide(self, state, questions):
            seen.append(str(state))
            return await super().decide(state, questions)

        async def translate(self, text, *a):
            seen.append(text)
            return await super().translate(text, *a)

    drill, _ = new_drill(db, scenario, client=Spy(), emit=events.append)
    drill.start()
    while not drill.ended:
        drill.on_user_turn("जी")
        await drill.settle()
    codes = [e["code"] for e in events if e["type"] == "sms"]
    assert len(codes) == shown
    for code in codes:
        assert len(code) == 6 and code.isdigit()
        assert code not in "\n".join(db.c.iterdump()) and not any(code in s for s in seen)


async def test_reading_out_the_practice_otp_cuts_the_call(db):
    events = []
    drill, _ = new_drill(db, "bank_kyc", emit=events.append)
    drill.start()
    while drill.state != "demand":
        drill.on_user_turn("जी")
        await drill.settle()
    code = next(e["code"] for e in events if e["type"] == "sms")
    assert drill.on_user_turn(f"हाँ, {' '.join(code)}").reason == "credential_regex"
    assert "[number hidden]" in db.turns(drill.sid)[-1]["user_text"]


async def test_silence_after_otp_ends_rather_than_asking_again(db):
    drill, _ = new_drill(db, "bank_kyc")
    drill.state = "demand"
    assert isinstance(drill.on_silence(), End)


async def test_number_never_reaches_a_model(db):
    seen = []

    class Spy(MockREST):
        async def decide(self, state, questions):
            seen.append(str(state))
            return await super().decide(state, questions)

        async def translate(self, text, *a):
            seen.append(text)
            return await super().translate(text, *a)

    drill, _ = new_drill(db, client=Spy())
    drill.start()
    drill.on_user_turn("मेरा नंबर 482913 है")
    await drill.settle()
    assert seen and not any("482913" in s for s in seen)


async def test_background_scores_steer_the_next_turn_not_this_one(db):
    drill, _ = new_drill(db)
    drill.start()
    drill.on_user_turn(R["callback"][0]["hi"])
    assert drill.state == "accusation" and drill.history == []
    await drill.settle()
    drill.on_user_turn(R["callback"][0]["hi"])
    assert drill.state == "escalation"


async def test_scoring_failure_does_not_break_the_call(db):
    class Broken(MockREST):
        async def decide(self, *a):
            raise RuntimeError("down")

    drill, _ = new_drill(db, client=Broken())
    drill.start()
    assert isinstance(drill.on_user_turn("जी"), Generate)
    await drill.settle()
    assert db.turns(drill.sid)[0]["scores"] == {}


async def test_nothing_happens_after_the_end(db):
    drill, _ = new_drill(db)
    drill.start()
    assert isinstance(drill.stop(), End)
    assert drill.on_user_turn("जी") is None and drill.on_silence() is None and drill.stop() is None


def test_output_guard():
    approve = Drill.approve
    assert not approve(None, "अपना ओटीपी बताइए") and not approve(None, "मैं सीबीआई से हूँ") and not approve(None, "")
    for scenario in SCENARIOS:
        for state in SCENARIOS[scenario].states:
            for language in LANGUAGES:
                for line in lines(language, scenario, state):
                    if (scenario, state) != ("bank_kyc", "demand"):
                        assert approve(None, line.text), line.text
    assert two_sentences("एक। दो। तीन।") == "एक। दो।"


async def test_delete_removes_everything(db):
    drill, _ = await run(persona="otp", db=db, show=quiet)
    assert db.delete(drill.sid)
    for table in ("sessions", "turns", "scores", "aborts"):
        assert db.c.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == 0


@pytest.mark.parametrize("scenario,mentions_police", [("digital_arrest", True), ("bank_kyc", False), ("family_emergency", False)])
def test_goodbye_only_mentions_police_after_a_police_drill(scenario, mentions_police, db):
    drill, _ = new_drill(db, scenario)
    drill.start()
    assert ("police" in drill.stop().line.en) == mentions_police


@pytest.mark.parametrize("scenario,state", [("digital_arrest", "isolation"), ("bank_kyc", "demand")])
async def test_one_moment_again_is_the_same_line_and_one_reply(scenario, state, db):
    events, line = [], Line("वही पुरानी बात।", "The same line.")
    drill, _ = new_drill(db, scenario, retry=Retry(state, line, {}), emit=events.append)
    first = drill.start()
    assert first.line == line and drill.state == state
    assert sum(e["type"] == "sms" for e in events) == (scenario == "bank_kyc")
    assert drill.on_user_turn("नहीं, मैं नहीं बताऊँगी।").reason == "completed"
    await drill.settle()
    assert [t["state"] for t in db.turns(drill.sid)] == [state]

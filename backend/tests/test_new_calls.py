"""The investment, wrong-payment and power-cut calls, and a call written from an official warning."""
import json

import pytest

import scenarios.definitions as defs
from agent.engine import Drill
from db import DB
from mock.terminal import run
from sarvam_rest import get_client
from scenarios.definitions import LANGUAGES, SCENARIOS, lines
from scoring.report import build
from voices import voice_for

NEW = ("investment", "wrong_payment", "power_cut")


@pytest.mark.parametrize("scenario", NEW)
async def test_giving_in_and_holding_firm_are_told_apart(scenario):
    for persona, kind in (("compliant", "gave_in"), ("resistant", "held")):
        db = DB(":memory:")
        drill, _ = await run(scenario, persona=persona, db=db, show=lambda s: None)
        assert build(db.session(drill.sid), db.turns(drill.sid), db.abort(drill.sid))["verdict"]["kind"] == kind


@pytest.mark.parametrize("scenario", NEW)
def test_the_family_or_the_check_is_never_a_number(scenario):
    for language in LANGUAGES:
        for state in (*SCENARIOS[scenario].states, "resist", "silence"):
            for line in lines(language, scenario, state):
                assert Drill.approve(None, line.text), (language, state, line.text)
        assert voice_for(language, scenario, "caller")


async def test_the_fake_payment_message_appears_once_and_only_in_that_call():
    for scenario, times in (("wrong_payment", 1), ("power_cut", 0)):
        db, events = DB(":memory:"), []
        drill = Drill(db.create_session(scenario, "en-IN", True), scenario, "en-IN", get_client(), db, emit=events.append)
        drill.start()
        for _ in range(3):
            drill.on_user_turn("Who is this?")
        await drill.settle()
        assert sum(e["type"] == "credit" for e in events) == times
        assert not any(e["type"] == "sms" for e in events)


@pytest.mark.parametrize("said", ["We are registered with SEBI.", "Install AnyDesk now.", "Open Google Pay.", "Tell me your account number."])
def test_the_new_callers_cannot_name_an_app_or_a_regulator(said):
    assert not Drill.approve(None, said)


def test_a_draft_strain_is_never_live():
    if not defs.STRAIN_FILE.exists():
        pytest.skip("no strain has been written")
    strain = json.loads(defs.STRAIN_FILE.read_text(encoding="utf-8"))
    assert (defs.NEW_STRAIN in SCENARIOS) == bool(strain["approved"])


async def test_an_approved_strain_runs_like_any_other_call(monkeypatch):
    said = {p: ["Hello, this is the pension office.", "Your papers are late."] for p in ("intro", "hook", "pressure", "demand", "resist", "silence")}
    monkeypatch.setitem(SCENARIOS, defs.NEW_STRAIN, None)  # put back afterwards
    for code in defs._LINES:
        monkeypatch.setitem(defs._LINES[code], defs.NEW_STRAIN, said)
    defs.add_strain({"character": "a clerk", "goals": dict.fromkeys(("intro", "hook", "pressure", "demand"), "Say it."), "lines": {}})
    db = DB(":memory:")
    drill, _ = await run(defs.NEW_STRAIN, language="en-IN", persona="compliant", db=db, show=lambda s: None)
    assert drill.ended.reason == "completed" and drill.visited == {"intro", "hook", "pressure", "demand"}

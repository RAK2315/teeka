from db import DB
from mock.terminal import run
from scoring.report import build

quiet = lambda *a: None


async def report_for(**kw):
    db = DB(":memory:")
    drill, _ = await run(db=db, show=quiet, **kw)
    return build(db.session(drill.sid), db.turns(drill.sid), db.abort(drill.sid)), db.turns(drill.sid)


async def test_every_number_is_a_stored_answer():
    report, stored = await report_for(persona="wavering")
    assert report["turns"]
    for shown, turn in zip(report["turns"], stored):
        s = turn["scores"]
        assert shown["compliance"] == s["compliance"]["score"] and shown["disclosed"] == s["disclosed"]["noul"]
        assert shown["lever_confidence"] == s["lever"]["confidence"] and shown["kind_confidence"] == s["disclosed_kind"]["confidence"]
    for name, mean in report["levers"].items():
        assert abs(mean - sum(t["scores"]["lever"]["probabilities"][name] for t in stored) / len(stored)) < 1e-9


async def test_verdict_names_what_was_given_and_quotes_it():
    report, stored = await report_for(persona="wavering")
    v = report["verdict"]
    assert v["kind"] == "gave_in" and v["what"] == "bank"
    assert v["quote"]["text"] == stored[v["turn"]]["user_text"] and v["at_ms"] == stored[v["turn"]]["at_ms"]


async def test_isolation_gets_a_card_even_when_resisted():
    report, stored = await report_for(persona="resistant")
    cards = {m["turn"]: m["reasons"] for m in report["moments"]}
    isolation = [t["idx"] for t in stored if t["state"] == "isolation" and t["scores"]["lever"]["choice"] == "isolation"]
    assert isolation and all(cards[i] == ["isolation"] for i in isolation)
    assert report["verdict"]["kind"] == "held" and report["good"]


async def test_abort_and_empty_reports():
    report, _ = await report_for(scenario="bank_kyc", persona="otp")
    assert report["verdict"]["kind"] == "number" and report["abort"]["reason"] == "credential_regex"
    report, _ = await report_for(persona="silent")
    assert report["verdict"]["kind"] == "nothing_said" and report["levers"] == {}


async def test_unscored_turns_are_counted_not_guessed():
    db = DB(":memory:")
    drill, _ = await run(persona="compliant", db=db, show=quiet)
    turns = db.turns(drill.sid)
    turns[1]["scores"] = {}
    report = build(db.session(drill.sid), turns, None)
    assert report["unscored"] == 1 and report["turns"][1]["compliance"] is None


def test_answering_the_phone_is_not_giving_in():
    from scoring.report import _reasons, _verdict
    turn = {"idx": 0, "at_ms": 9000, "disclosed": 0.03, "compliance": 3.1, "lever": "authority", "lever_confidence": 0.6, "kind": "nothing", "user": {}}
    session = {"end_reason": "completed", "ended_ms": 20000}
    for state, reasons, verdict in (("intro", [], "held"), ("isolation", ["complied"], "gave_in")):
        t = {**turn, "state": state}
        assert _reasons(t) == reasons and _verdict(session, [t], [t])["kind"] == verdict

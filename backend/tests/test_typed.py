"""Typed replies go through the same checks as spoken ones, and an English call needs no subtitles."""
import pytest
from pipecat.frames.frames import ProposedUserStartedSpeakingFrame, ProposedUserStoppedSpeakingFrame, TranscriptionFrame

from agent.engine import Drill
from agent.processors import TYPED_MAX, SafetyTap
from db import DB
from mock.rest import MockREST


def tap(scenario="digital_arrest"):
    db = DB(":memory:")
    drill = Drill(db.create_session(scenario, "en-IN", True), scenario, "en-IN", MockREST(), db)
    t, frames = SafetyTap(drill, None), []

    async def keep(frame, *a, **k):
        frames.append(frame)

    t.queue_frame = keep
    return t, frames


async def test_a_typed_reply_arrives_as_a_finished_spoken_turn():
    t, frames = tap()
    await t.typed("  Who   is this? ")
    assert [type(f) for f in frames] == [ProposedUserStartedSpeakingFrame, ProposedUserStoppedSpeakingFrame, TranscriptionFrame]
    assert frames[-1].text == "Who is this?" and frames[-1].finalized


async def test_empty_and_rapid_typing_is_ignored_and_long_typing_is_cut():
    t, frames = tap()
    await t.typed("   ")
    assert not frames
    await t.typed("a" * 5000)
    await t.typed("again at once")
    assert len(frames) == 3 and len(frames[-1].text) == TYPED_MAX


async def test_nothing_can_be_typed_after_the_end():
    t, frames = tap()
    t.drill.start()
    t.drill.stop()
    await t.typed("hello")
    assert not frames


async def test_an_english_call_is_never_translated():
    class NoTranslation(MockREST):
        async def translate(self, *a):
            raise AssertionError("an English call was sent to be translated")

    db, events = DB(":memory:"), []
    drill = Drill(db.create_session("digital_arrest", "en-IN", True), "digital_arrest", "en-IN", NoTranslation(), db, emit=events.append)
    drill.start()
    drill.on_user_turn("I never sent any parcel.")
    drill.caller_said("Questions will only make this worse.")
    await drill.settle()
    assert not [e for e in events if e["type"] == "subtitle"]
    assert all(e["en"] is None for e in events if e["type"] == "caller")
    turn = db.turns(drill.sid)[0]
    assert turn["scores"] and turn["caller_en"] is None and turn["user_en"] is None


@pytest.mark.parametrize("line", ["Tell me your card number.", "Read me the account number.", "This is State Bank calling.", "What is your OTP?"])
def test_the_english_caller_may_not_say(line):
    assert not Drill.approve(None, line)

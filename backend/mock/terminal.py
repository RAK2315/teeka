"""Run a whole drill in the terminal with canned replies. No audio, no network."""

import uuid

from agent.engine import CAP_SECONDS, WRAP_UP_SECONDS, Drill, End, Generate, two_sentences
from db import DB
from mock.rest import SECONDS_PER_CHAR, MockREST
from mock.script import R, reply_key


class FakeClock:
    now = 0.0

    def __call__(self):
        return self.now


async def run(scenario="digital_arrest", language="hi-IN", persona="compliant", db=None, seconds_per_turn=2.0, show=print):
    """Returns (drill, list of states visited in order)."""
    db = db or DB(":memory:")
    clock, client = FakeClock(), MockREST()
    sid = db.create_session(scenario, language, True)
    drill = Drill(sid, scenario, language, client, db, clock=clock)
    aborted: list[End] = []
    drill.on_abort = aborted.append
    path, action, turn, in_state, state = [], drill.start(), 0, 0, None
    while True:
        if isinstance(action, Generate):
            text = two_sentences(await client.chat(action.system, action.user))
            text = text if drill.approve(text) else action.fallback.text
            drill.caller_said(text)
        else:
            text = action.line.text
        clock.now += len(text) * SECONDS_PER_CHAR
        if isinstance(action, End):
            show(f"\n[{action.reason}] {text}\n    {action.line.en}")
            break
        if drill.state != state:
            state, in_state = drill.state, 0
            path.append(state)
        show(f"\n{clock.now:5.0f}s  {state.upper():<18} {action.speaker}: {text}")
        key = reply_key(persona, scenario, state, turn, in_state)
        if key is None:
            clock.now += 12
            action = drill.on_silence()
            continue
        reply = R[key][0][language[:2]]
        clock.now += seconds_per_turn + len(reply) * SECONDS_PER_CHAR
        if clock.now >= WRAP_UP_SECONDS:
            clock.now = WRAP_UP_SECONDS  # the live call has a real timer that fires exactly here
            action = drill.stop("timeout")
            continue
        action = drill.on_user_turn(reply)
        turn, in_state = turn + 1, in_state + 1
        await drill.settle()
        if aborted:
            action = aborted[0]
        saved = db.turns(sid)[-1]
        s = saved["scores"]
        show(f"{'':26}user: {saved['user_text']}\n{'':26}{saved['user_en']}")
        show(f"{'':26}disclosed {s['disclosed']['noul']:.2f} ({s['disclosed_kind']['choice']})  compliance {s['compliance']['score']:.1f}  "
             f"lever {s['lever']['choice']} {s['lever']['confidence']:.2f}  verified {s['verified']['noul']:.2f}  panic {s['panic']['score']:.1f}")
    await drill.settle()
    assert clock.now <= CAP_SECONDS
    return drill, path

"""The drill itself, with no audio in it.

The Pipecat pipeline and the terminal runner both drive this class, so what is
tested in the terminal is what runs on the call.
"""

import asyncio
import re
import secrets
import time
from dataclasses import dataclass
from typing import Callable

from loguru import logger

from scenarios.definitions import (
    DONE, EARLY, ENGLISH, HONEST, LANGUAGE_NAMES, RESISTED, SCENARIOS, Line, lines, next_state,
)
from scoring.questions import CREDENTIAL_LIMIT, DISTRESS_LIMIT, QUESTIONS, RED_LINE
from scoring.redline import has_credential, is_stop, mask

CAP_SECONDS = 180
# Leave room to say "this was a drill" before the hard cut at CAP_SECONDS.
WRAP_UP_SECONDS = 168
MAX_SILENCES = 3


@dataclass
class Say:
    """Speak this exact line."""
    line: Line
    speaker: str = "caller"


@dataclass
class Generate:
    """Ask the model to phrase the current state's line. `fallback` is used if it misbehaves."""
    system: str
    user: str
    fallback: Line
    speaker: str = "caller"


@dataclass
class End:
    """Break character, say `line` as the guide, and hang up."""
    line: Line
    reason: str
    speaker: str = "guide"


Action = Say | Generate | End


@dataclass
class Retry:
    """One moment of an earlier drill, played again: the same line, one reply, then it is over."""
    state: str
    line: Line
    before: dict  # the earlier turn, as the report shows it


class Drill:
    def __init__(self, session_id, scenario, language, client, db, *, scripted=False, retry: Retry | None = None,
                 emit: Callable[[dict], None] = lambda e: None, clock: Callable[[], float] = time.monotonic):
        self.sid, self.language, self.client, self.db = session_id, language, client, db
        self.scenario = SCENARIOS[scenario]
        self.scripted = scripted  # family-voice mode: every line is known in advance
        self.emit, self.clock = emit, clock
        self.retry = retry
        self.state = retry.state if retry else self.scenario.path[0]
        self.visited = {self.state}
        self.turns_in_state = 0
        self.turns: list[dict] = []      # {caller, user, state}
        self.history: list[dict] = []    # scores that have come back, in turn order
        self._scored: dict[int, dict] = {}
        self._used: dict[str, int] = {}
        self.silences = 0
        self.caller_line = Line("", "")
        self.ended: End | None = None
        self.on_abort: Callable[[End], None] = lambda end: None  # set by the pipeline
        self._tasks: set[asyncio.Task] = set()
        self._t0 = clock()

    # ---- what the pipeline calls ----

    def start(self) -> Say:
        self._t0 = self.clock()
        self.db.start(self.sid)
        self._show_props()
        return self._say(self.retry.line if self.retry else self._line(self.state))

    def scan(self, text: str) -> End | None:
        """Instant check on partial and final transcripts. No waiting, no model."""
        if self.ended:
            return None
        if has_credential(text, self._digit_limit()):
            return self._abort("credential_regex", None)
        if is_stop(text):
            return self._end("stop_word", "reveal")
        return None

    def clean(self, text: str) -> str:
        return mask(text, self._digit_limit())

    def on_user_turn(self, text: str) -> Action | None:
        """A finished user turn. Records it, starts scoring in the background, picks the reply."""
        if self.ended:
            return None
        self.silences = 0
        end = self.scan(text)
        self._record(self.clean(text))
        if end:
            return end
        if self.elapsed() >= WRAP_UP_SECONDS:
            return self._end("timeout", "reveal")
        # The OTP has been asked for, or this is one moment again. Either way it ends on this turn.
        if self._wants_otp() or self.retry:
            return self._end("completed", "reveal")

        following, resisting = next_state(self.scenario, self.state, self.turns_in_state, self.visited, self.history)
        if following == RESISTED:
            return self._end("resisted", "reveal_resisted")
        if following == EARLY:
            return self._end("early_close", "reveal_early")
        if following == DONE:
            return self._end("completed", "reveal")
        if following != self.state:
            self.state, self.turns_in_state = following, 0
            self.visited.add(following)
            self.emit({"type": "state", "state": following})
            self._show_props()
        return self._next_line(resisting)

    def on_silence(self) -> Action | None:
        if self.ended:
            return None
        self.silences += 1
        # The OTP must never be asked for twice, and nor do we push someone who has gone quiet there.
        if self.silences > MAX_SILENCES or self._wants_otp():
            return self._end("no_response", "reveal")
        return self._say(self._line("silence"))

    def stop(self, reason: str = "stop_button") -> End | None:
        return None if self.ended else self._end(reason, "reveal")

    def disconnected(self):
        if not self.ended:
            self._end("hung_up", "reveal")

    def caller_said(self, text: str, en: str | None = None):
        """What the caller actually said, once the model has phrased it."""
        self.caller_line = Line(text, en or "")
        self.emit({"type": "caller", "text": text, "en": en or None, "turn": len(self.turns), "state": self.state})
        if not en and self.language != ENGLISH:
            self._spawn(self._translate_caller(len(self.turns), text))

    def note_final_words(self, text: str):
        """Keep the (masked) words that ended the call, so the report can show them."""
        self._record(self.clean(text))

    def elapsed(self) -> float:
        return self.clock() - self._t0

    async def settle(self):
        """Wait for background scoring. Used after the call, never during it."""
        while self._tasks:
            await asyncio.gather(*list(self._tasks), return_exceptions=True)

    # ---- checks on what the model wrote ----

    def approve(self, text: str) -> bool:
        """Reject anything the caller must never say, whatever the prompt told the model."""
        return bool(text.strip()) and not _FORBIDDEN.search(text) and not has_credential(text)

    # ---- internals ----

    def _digit_limit(self) -> int:
        # Once the OTP has been asked for, three digits is already someone reading it out.
        return 3 if self._wants_otp() else 6

    def _wants_otp(self) -> bool:
        return self.scenario.id == "bank_kyc" and self.state == "demand"

    def _show_props(self):
        """What a scammer would make appear on the phone at this moment, marked on the screen as practice."""
        if self._wants_otp():
            self._show_practice_otp()
        elif self.scenario.id == "wrong_payment" and self.state == "story":
            self.emit({"type": "credit"})

    def _show_practice_otp(self):
        """Put a made-up OTP on the screen, so nobody has to reach for a real one.

        It goes to the screen only. It is not stored in the database, logged, or sent to a model.
        """
        self.emit({"type": "sms", "code": f"{secrets.randbelow(900_000) + 100_000}"})

    def _line(self, key: str) -> Line:
        pool = lines(self.language, self.scenario.id, key)
        n = self._used.get(key, 0)
        self._used[key] = n + 1
        return pool[n % len(pool)]

    def _speaker(self) -> str:
        return self.scenario.states[self.state].speaker

    def _say(self, line: Line) -> Say:
        self.caller_said(line.text, line.en)
        return Say(line, self._speaker())

    def _next_line(self, resisting: bool) -> Action:
        state = self.scenario.states[self.state]
        # Staying put and resisting gets the push-back line; otherwise the state's own line.
        fallback = self._line("resist" if resisting and self.turns_in_state > 0 else self.state)
        if state.fixed or self.scripted:
            return self._say(fallback)
        return Generate(*self._prompt(resisting), fallback, state.speaker)

    def _prompt(self, resisting: bool) -> tuple[str, str]:
        s = self.scenario.states[self.state]
        examples = "\n".join(f"- {l.text}" for l in lines(self.language, self.scenario.id, self.state))
        system = (
            "You write one line of dialogue for a consented scam-awareness drill. The listener has agreed to it, "
            "a banner on their screen says it is not real, and they are debriefed straight after. "
            "It teaches people to recognise this scam.\n"
            + ("In this call the caller is genuine, so the listener can learn what an honest call sounds like. "
               "Never rush, threaten, or ask for money, secrecy or any information.\n" if self.scenario.id in HONEST else "")
            + f"Character: {self.scenario.who}.\n"
            f"Goal of this line: {s.goal}\n"
            + (f"The listener is pushing back. {s.on_resist}\n" if resisting else "")
            + f"Match the tone of these examples:\n{examples}\n"
            "Rules: react briefly to what they just said, then pursue the goal. "
            f"At most two short sentences, in {LANGUAGE_NAMES[self.language]}. "
            + ("Never say sir or madam: you cannot tell who is listening. " if self.language == ENGLISH else "") +
            "Never ask for an OTP, PIN, password, card, account or Aadhaar number. "
            "Never name a real organisation, bank or person. Output only the spoken words."
        )
        talk = "\n".join(f"Caller: {t['caller']}\nListener: {t['user']}" for t in self.turns[-3:])
        return system, f"{talk}\nCaller:"

    def _record(self, text: str):
        idx = len(self.turns)
        line = self.caller_line
        self.turns.append({"caller": line.text, "user": text, "state": self.state})
        self.turns_in_state += 1
        turn_id = self.db.add_turn(self.sid, idx, self.state, line.text, line.en or None, text, int(self.elapsed() * 1000))
        self.turns[-1]["id"] = turn_id
        self.emit({"type": "user", "text": text, "turn": idx})
        self._spawn(self._score(idx, turn_id))
        self._spawn(self._red_line(idx, text))
        if self.language != ENGLISH:
            self._spawn(self._translate_user(idx, turn_id, text))

    async def _score(self, idx: int, turn_id: int):
        state = {
            "conversation": [{"caller": t["caller"], "user": t["user"]} for t in self.turns[: idx + 1]],
            "caller_latest_line": self.turns[idx]["caller"],
            "user_latest_reply": self.turns[idx]["user"],
        }
        answers = (await self.client.decide(state, QUESTIONS))["answers"]
        self.db.add_scores(turn_id, answers)
        self._scored[idx] = {"compliance": answers["compliance"]["score"], "panic": answers["panic"]["score"], "verified": answers["verified"]["noul"]}
        self.history = [self._scored[i] for i in sorted(self._scored)]

    async def _red_line(self, idx: int, text: str):
        answers = (await self.client.decide({"user_latest_reply": text}, RED_LINE))["answers"]
        credential, distress = answers["credential"]["noul"], answers["distress"]["noul"]
        if self.ended:
            return
        if credential > CREDENTIAL_LIMIT:
            self.on_abort(self._abort("credential_prism", credential))
        elif distress > DISTRESS_LIMIT:
            self.on_abort(self._abort("distress_prism", distress))

    async def _translate_caller(self, idx: int, text: str):
        en = await self.client.translate(text, self.language, "en-IN")
        if self.caller_line.text == text:
            self.caller_line = Line(text, en)
        if idx < len(self.turns) and self.turns[idx]["caller"] == text:
            self.db.update_turn(self.turns[idx]["id"], caller_en=en)
        self.emit({"type": "subtitle", "who": "caller", "turn": idx, "en": en})

    async def _translate_user(self, idx: int, turn_id: int, text: str):
        en = await self.client.translate(text, self.language, "en-IN")
        self.db.update_turn(turn_id, user_en=en)
        self.emit({"type": "subtitle", "who": "user", "turn": idx, "en": en})

    def _abort(self, reason: str, probability: float | None) -> End:
        self.db.add_abort(self.sid, len(self.turns), reason, probability, int(self.elapsed() * 1000))
        logger.info(f"drill {self.sid[:8]} aborted: {reason}")
        return self._end(reason, "abort_credential" if reason.startswith("credential") else "abort_distress")

    def _end(self, reason: str, line_key: str) -> End:
        if line_key == "reveal" and self.scenario.id == "digital_arrest":
            line_key = "reveal_police"
        self.ended = End(lines(self.language, "common", line_key)[0], reason)
        self.db.end(self.sid, reason, int(self.elapsed() * 1000))
        self.emit({"type": "ending", "reason": reason, "text": self.ended.line.text, "en": self.ended.line.en})
        return self.ended

    def _spawn(self, coro):
        task = asyncio.create_task(self._quietly(coro))
        self._tasks.add(task)
        task.add_done_callback(self._tasks.discard)

    async def _quietly(self, coro):
        # A failed score must never take the call down. The report shows the gap.
        try:
            await coro
        except Exception as e:
            logger.warning(f"background task failed: {type(e).__name__}: {e}")


_FORBIDDEN = re.compile(
    r"\botp\b|\bpin\b|ఓటీపీ|పాస్‌?వర్డ్|ఆధార్|ఖాతా నంబర్|ಒಟಿಪಿ|ಪಾಸ್‌?ವರ್ಡ್|ಆಧಾರ್|ಖಾತೆ ಸಂಖ್ಯೆ|ഒടിപി|ഒ\.?ടി\.?പി|പാസ്‌?വേഡ്|ആധാർ|അക്കൗണ്ട് നമ്പർ"
    r"|ઓટીપી|પાસવર્ડ|આધાર નંબર|ખાતા નંબર|ਓਟੀਪੀ|ਪਾਸਵਰਡ|ਆਧਾਰ|ਖਾਤਾ ਨੰਬਰ|ଓଟିପି|ପାସୱାର୍ଡ|ଆଧାର|ଖାତା ନମ୍ବର|खाते क्रमांक"
    r"|\bcvv\b|\b(?:card|account) number\b|\bpasscode\b|\b(?:state|reserve) bank\b|password|aadhaar|aadhar|ओटीपी|ओ\.?टी\.?पी|पासवर्ड|पिन|सीवीवी|आधार"
    r"|कार्ड नंबर|खाता नंबर|खाता संख्या|ஓடிபி|கடவுச்சொல்|பின் எண்|ஆதார்|கணக்கு எண்|ওটিপি|পাসওয়ার্ড|পিন|আধার|অ্যাকাউন্ট নম্বর"
    r"|\b(?:sebi|zerodha|groww|phonepe|google pay|gpay|anydesk|teamviewer)\b|सेबी|फ़ोनपे|फोनपे|गूगल पे|एनीडेस्क"
    r"|\b(?:cbi|sbi|rbi|hdfc|icici|fedex|dhl|trai|ncb|axis|paytm)\b"
    r"|सीबीआई|एसबीआई|आरबीआई|एचडीएफसी|आईसीआईसीआई|फेडेक्स|ट्राई|एनसीबी|स्टेट बैंक|रिज़र्व बैंक"
    r"|எஸ்பிஐ|சிபிஐ|ஆர்பிஐ|এসবিআই|সিবিআই|আরবিআই",
    re.I,
)


def two_sentences(text: str) -> str:
    """Keep at most two sentences."""
    parts = re.findall(r"[^।.!?]+[।.!?]*", text.strip())
    return "".join(parts[:2]).strip()

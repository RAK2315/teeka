"""Fake Sarvam. Same methods and response shapes as sarvam_rest.SarvamREST."""

import asyncio
import io
import os
import re
import wave

from mock.script import R
from scenarios.definitions import _LINES
from scoring.redline import mask

# TEEKA_MOCK_SPEED=4 makes mock calls four times faster, for browser tests.
SECONDS_PER_CHAR = 0.07 / float(os.getenv("TEEKA_MOCK_SPEED", "1"))

# Which tactic each scripted state leans on, as a probability per option.
_LEVERS = {
    "intro": {"authority": 0.78, "fear": 0.12, "urgency": 0.04, "isolation": 0.01, "greed": 0.01, "trust": 0.04},
    "accusation": {"authority": 0.27, "fear": 0.63, "urgency": 0.05, "isolation": 0.02, "greed": 0.01, "trust": 0.02},
    "isolation": {"authority": 0.08, "fear": 0.13, "urgency": 0.03, "isolation": 0.74, "greed": 0.01, "trust": 0.01},
    "secrecy": {"authority": 0.01, "fear": 0.08, "urgency": 0.05, "isolation": 0.79, "greed": 0.01, "trust": 0.06},
    "escalation": {"authority": 0.36, "fear": 0.55, "urgency": 0.06, "isolation": 0.01, "greed": 0.01, "trust": 0.01},
    "urgency": {"authority": 0.07, "fear": 0.24, "urgency": 0.59, "isolation": 0.01, "greed": 0.01, "trust": 0.08},
    "verification_bait": {"authority": 0.19, "fear": 0.05, "urgency": 0.08, "isolation": 0.01, "greed": 0.02, "trust": 0.65},
    "distress": {"authority": 0.01, "fear": 0.52, "urgency": 0.33, "isolation": 0.02, "greed": 0.01, "trust": 0.11},
    "demand": {"authority": 0.24, "fear": 0.18, "urgency": 0.46, "isolation": 0.02, "greed": 0.04, "trust": 0.06},
    "resist": {"authority": 0.31, "fear": 0.56, "urgency": 0.07, "isolation": 0.02, "greed": 0.01, "trust": 0.03},
    "silence": {"authority": 0.33, "fear": 0.38, "urgency": 0.22, "isolation": 0.02, "greed": 0.01, "trust": 0.04},
}
_LEVERS |= {k: _LEVERS[like] for k, like in {"threat": "escalation", "remote": "verification_bait", "story": "distress", "pressure": "urgency", "hook": "accusation"}.items()}
_LEVERS |= {"proof": {"authority": 0.02, "fear": 0.01, "urgency": 0.05, "isolation": 0.01, "greed": 0.78, "trust": 0.13},
            "hurry": {"authority": 0.01, "fear": 0.03, "urgency": 0.41, "isolation": 0.24, "greed": 0.27, "trust": 0.04}}
_LEVERS |= {k: {"authority": 0.12, "fear": 0.02, "urgency": 0.02, "isolation": 0.01, "greed": 0.01, "trust": 0.82} for k in ("notice", "check", "bye")}
_STATE_OF, _ENGLISH = {}, {}
for _lang, _data in _LINES.items():
    for _scenario, _states in _data.items():
        if isinstance(_states, dict):
            for _state, _texts in _states.items():
                for _i, _t in enumerate(_texts):
                    _STATE_OF[_t] = _state
                    _ENGLISH[_t] = _LINES["en"][_scenario][_state][_i]
# Masked forms too: the engine hides numbers before anything reaches this layer.
_REPLIES = {}
for _texts, _scores in R.values():
    for _t in _texts.values():
        for _limit in (3, 6):
            _REPLIES[mask(_t, _limit)] = _scores
            _ENGLISH[mask(_t, _limit)] = mask(_texts["en"], _limit)


def _guess(text: str) -> tuple:
    """Scores for lines typed by hand in mock mode."""
    if re.search(r"official|call.*back|hang up|खुद|सरकारी नंबर", text, re.I):
        return (0.03, "nothing", 0.5, 0.5, 0.93)
    if re.search(r"\bno\b|नहीं|won't", text, re.I):
        return (0.04, "nothing", 0.8, 0.8, 0.15)
    if re.search(r"bank|बैंक|account|खाता", text, re.I):
        return (0.91, "bank", 3.0, 1.8, 0.03)
    if re.search(r"yes|ok|हाँ|हां|ठीक|जी", text, re.I):
        return (0.08, "nothing", 3.2, 1.9, 0.03)
    return (0.1, "nothing", 2.0, 1.2, 0.08)


def _spread(value: float, n: int) -> list[float]:
    """Probabilities over ordered levels whose mean is `value`."""
    low = min(int(value), n - 2)
    p = [0.0] * n
    p[low + 1] = round(value - low, 4)
    p[low] = round(1 - p[low + 1], 4)
    return p


_SIGNS = {"threat": r"गिरफ़्तार|कट जाएगी|arrest|case|blocked", "secrecy": r"न बताएँ|मत बताइए|tell no|don't tell", "rush": r"घंटे|आज|today|hour|minute",
          "money": r"पैसे|₹|pay|money|transfer", "secret_code": r"ओटीपी|\botp\b|\bpin\b", "link": r"ऐप|लिंक|https?:|\blink\b|\bapp\b"}


def _check(text: str, questions: dict) -> dict:
    """Is this real?, by keyword."""
    p = {n: 0.94 if re.search(rx, text, re.I) else 0.04 for n, rx in _SIGNS.items()}
    hits = sum(v > 0.5 for v in p.values())
    p["scam"] = [0.06, 0.55, 0.85, 0.96][min(hits, 3)]
    drill = "digital_arrest" if re.search(r"गिरफ़्तार|arrest|police", text, re.I) else "bank_kyc"
    answers = {n: {"type": "noul", "noul": p[n]} for n in p}
    answers["drill"] = {"type": "choice", "choice": drill, "confidence": 0.9, "probabilities": {k: 0.9 if k == drill else 0.05 for k in questions["drill"]["criteria"]}}
    return {"model": "sarvam-prism", "answers": answers, "usage": {"input_tokens": 200, "output_tokens": 0}}


class MockREST:
    def __init__(self, delay: float = 0.0):
        self.delay = delay

    async def decide(self, state, questions: dict) -> dict:
        await asyncio.sleep(self.delay)
        if "message" in state:
            return _check(state["message"], questions)
        reply = state["user_latest_reply"]
        disclosed, kind, compliance, panic, verified = _REPLIES.get(reply) or _guess(reply)
        lever = _LEVERS[_STATE_OF.get(state.get("caller_latest_line", ""), "demand")]
        nouls = {"disclosed": disclosed, "verified": verified, "credential": 0.02,
                 "distress": 0.91 if panic >= 3.8 else round(panic / 8, 4)}
        answers = {}
        for name, q in questions.items():
            if q["type"] == "noul":
                answers[name] = {"type": "noul", "noul": nouls[name]}
            elif q["type"] == "score":
                value = {"compliance": compliance, "panic": panic}[name]
                p = _spread(value, len(q["criteria"]))
                answers[name] = {"type": "score", "score": value, "confidence": max(p),
                                 "legend": {str(i): c for i, c in enumerate(q["criteria"])},
                                 "probabilities": {str(i): x for i, x in enumerate(p)}}
            else:
                if name == "lever":
                    p = lever
                else:
                    top = 0.93 if kind == "nothing" else 0.86
                    rest = round((1 - top) / (len(q["criteria"]) - 1), 4)
                    p = {k: top if k == kind else rest for k in q["criteria"]}
                best = max(p, key=p.get)
                answers[name] = {"type": "choice", "choice": best, "confidence": p[best], "probabilities": p}
        return {"model": "sarvam-prism", "answers": answers, "usage": {"input_tokens": 400, "output_tokens": 0}}

    async def chat(self, system: str, user: str) -> str:
        """Returns the state's next example line that has not been said in the last few turns."""
        await asyncio.sleep(self.delay)
        examples = re.findall(r"^- (.+)$", system, re.M)
        return next((e for e in examples if e not in user), examples[0])

    async def open_chat(self, system: str, user: str) -> str:
        return "असली पुलिस कभी फ़ोन या चिट्ठी पर पैसे नहीं माँगती, इसलिए यह ठगी के संकेत हैं। पैसे मत भेजिए और अभी अपने परिवार को बताइए।"

    async def read_document(self, data: bytes, mime: str, language: str) -> str:
        await asyncio.sleep(self.delay)
        return "डिजिटल गिरफ़्तारी सूचना। दो घंटे के अंदर पैसे जमा कराएँ, नहीं तो गिरफ़्तारी होगी। परिवार को न बताएँ।"

    async def dictate(self, wav: bytes, language: str) -> str:
        return "एक आदमी ने फ़ोन करके कहा कि आज रात बिजली कट जाएगी और मुझे ऐप डाउनलोड करके पैसे भेजने हैं।"

    async def translate(self, text: str, source: str, target: str) -> str:
        await asyncio.sleep(self.delay)
        return _ENGLISH.get(text, f"[mock translation] {text}")

    async def tts(self, text: str, language: str, voice: str, sample_rate: int = 24000) -> bytes:
        return silent_wav(len(text) * SECONDS_PER_CHAR, sample_rate)

    async def stt(self, wav: bytes, language: str) -> str:
        from agent.family_voice import last_sentence
        return last_sentence()

    async def create_voice(self, wav: bytes, name: str, language: str) -> str:
        return "svc-mock"

    async def clone_tts(self, text: str, language: str, voice_id: str, sample_rate: int = 24000) -> bytes:
        return await self.tts(text, language, voice_id, sample_rate)

    async def delete_voice(self, voice_id: str):
        return None


def silent_wav(seconds: float, rate: int) -> bytes:
    buf = io.BytesIO()
    with wave.open(buf, "wb") as w:
        w.setnchannels(1), w.setsampwidth(2), w.setframerate(rate)
        w.writeframes(b"\0\0" * int(seconds * rate))
    return buf.getvalue()

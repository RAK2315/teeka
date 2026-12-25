"""Timings for one call. Off unless TEEKA_TRACE=1. Holds loudness and event times only: no words, no audio.

Writes data/trace/<session>.jsonl, which backend/tools/trace_report.py reads.
"""

import json
import os
import time

import numpy as np
from pipecat.frames.frames import (
    BotStartedSpeakingFrame, BotStoppedSpeakingFrame, EndWorkerFrame, ErrorFrame, InputAudioRawFrame, InterruptionFrame,
    LLMContextFrame, LLMTextFrame, OutputAudioRawFrame, ProposedUserStartedSpeakingFrame,
    ProposedUserStoppedSpeakingFrame, TranscriptionFrame,
)
from pipecat.observers.base_observer import BaseObserver

from db import DATA

_EVENTS = {
    BotStartedSpeakingFrame: "bot_start", BotStoppedSpeakingFrame: "bot_stop", InterruptionFrame: "interruption",
    ProposedUserStartedSpeakingFrame: "user_start", ProposedUserStoppedSpeakingFrame: "user_stop",
    TranscriptionFrame: "transcript", EndWorkerFrame: "broke_character",
}


class Trace(BaseObserver):
    @classmethod
    def if_enabled(cls, drill, gate):
        return cls(drill, gate) if os.getenv("TEEKA_TRACE") == "1" else None

    def __init__(self, drill, gate):
        super().__init__()
        self.drill, self.gate = drill, gate
        self.rows: list[dict] = []
        self._seen: set[int] = set()

    def add(self, kind: str, **more):
        self.rows.append({"t": round(time.monotonic() - self.drill._t0, 3), "k": kind, **more})

    async def on_push_frame(self, data):
        frame, source = data.frame, type(data.source).__name__
        if isinstance(frame, InputAudioRawFrame):
            if source.endswith("InputTransport"):
                self.add("in", rms=_rms(frame.audio))
        elif isinstance(frame, OutputAudioRawFrame):
            if source.endswith("OutputTransport"):  # pushed on once it has been written out
                self.add("out", rms=_rms(frame.audio))
        elif isinstance(frame, LLMTextFrame):
            if source == "LineGuard":
                pending = self.gate.pending
                self.add("line", by="script" if pending and frame.text.strip() == pending.fallback.text else "model")
        elif isinstance(frame, LLMContextFrame):
            if source == "DrillGate":
                self.add("ask_model", state=self.drill.state)
        elif isinstance(frame, ErrorFrame):
            if frame.id not in self._seen:
                self._seen.add(frame.id)
                self.add("error", source=source, text=str(frame.error)[:200])
        elif (kind := _EVENTS.get(type(frame))) and kind not in self._recent():
            self.add(kind)

    def _recent(self) -> set[str]:
        """Kinds logged in the last 50 ms: every processor passes a frame on, so each is seen many times."""
        now, kinds = time.monotonic() - self.drill._t0, set()
        for row in reversed(self.rows):
            if now - row["t"] > 0.05:
                break
            kinds.add(row["k"])
        return kinds

    def save(self):
        folder = DATA / "trace"
        folder.mkdir(parents=True, exist_ok=True)
        end = {"k": "end", "t": round(self.drill.elapsed(), 3), "reason": self.drill.ended.reason, "turns": len(self.drill.turns)}
        with open(folder / f"{self.drill.sid}.jsonl", "w", encoding="utf-8") as f:
            f.writelines(json.dumps(r) + "\n" for r in [*self.rows, end])


def _rms(audio: bytes) -> int:
    samples = np.frombuffer(audio, dtype=np.int16).astype(np.float32)
    return int(np.sqrt(np.mean(samples**2))) if len(samples) else 0

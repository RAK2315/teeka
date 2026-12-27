"""The three small processors that put the drill in charge of the Pipecat pipeline.

  transport.input > stt > SafetyTap > user_aggregator > DrillGate > llm > LineGuard > tts > transport.output
"""

import asyncio
import re
import time

from pipecat.frames.frames import (
    BotStartedSpeakingFrame,
    EndWorkerFrame,
    Frame,
    InterimTranscriptionFrame,
    InterruptionFrame,
    LLMContextFrame,
    LLMFullResponseEndFrame,
    LLMFullResponseStartFrame,
    LLMTextFrame,
    ProposedUserStartedSpeakingFrame,
    ProposedUserStoppedSpeakingFrame,
    TranscriptionFrame,
    TTSSpeakFrame,
    TTSUpdateSettingsFrame,
)
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.utils.time import time_now_iso8601

from agent.engine import Action, Drill, End, Generate, Say

TYPED_MAX, TYPED_GAP = 300, 1.0  # letters in one typed reply, and seconds between two
MODEL_PATIENCE = 3.5  # seconds before the scripted line is used instead of the model's


class DrillGate(FrameProcessor):
    """Replaces "send the whole chat to the model" with whatever the drill decides."""

    def __init__(self, drill: Drill, settings_for_voice):
        super().__init__()
        self.drill = drill
        self._settings_for_voice = settings_for_voice
        self._speaker = "caller"
        self.pending: Generate | None = None
        self._finished = False
        drill.on_abort = lambda end: self.create_task(self.perform(end))

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMContextFrame) and direction == FrameDirection.DOWNSTREAM:
            text = _last_user_text(frame.context)
            if text:
                await self.perform(self.drill.on_user_turn(text))
            return
        await self.push_frame(frame, direction)

    async def perform(self, action: Action | None):
        if action is None or self._finished:
            return
        if isinstance(action, End):
            self._finished = True
            self.pending = None
            await self.broadcast_interruption()
            await self._use_voice(action.speaker)
            speak = TTSSpeakFrame(action.line.text)
            speak.interruptible = False  # nobody can talk over "you are safe"
            await self.push_frame(speak)
            await self.push_frame(EndWorkerFrame())
            return
        await self._use_voice(action.speaker)
        if isinstance(action, Say):
            await self.push_frame(TTSSpeakFrame(action.line.text))
        else:
            self.pending = action
            await self.push_frame(LLMContextFrame(LLMContext([
                {"role": "system", "content": action.system},
                {"role": "user", "content": action.user},
            ])))

    async def _use_voice(self, speaker: str):
        if speaker != self._speaker:
            self._speaker = speaker
            settings = self._settings_for_voice(speaker)
            if settings is not None:
                await self.push_frame(TTSUpdateSettingsFrame(delta=settings))


class SafetyTap(FrameProcessor):
    """Sees every transcript first: ends the drill on a stop word or a number, and hides
    numbers before the text goes anywhere else."""

    def __init__(self, drill: Drill, gate: DrillGate):
        super().__init__()
        self.drill, self.gate = drill, gate
        self._turn_text = ""
        self._stopped_at: float | None = None
        self._typed_at = 0.0

    async def typed(self, text: str):
        """A reply that was typed. It enters here as if it had just been heard, so every check below applies to it."""
        text = " ".join(text.split())[:TYPED_MAX]
        if not text or self.drill.ended or time.monotonic() - self._typed_at < TYPED_GAP:
            return
        self._typed_at = time.monotonic()
        for frame in (ProposedUserStartedSpeakingFrame(), ProposedUserStoppedSpeakingFrame(),
                      TranscriptionFrame(text, "", time_now_iso8601(), finalized=True)):
            await self.queue_frame(frame)

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, BotStartedSpeakingFrame) and self._stopped_at and self.drill.turns:
            ms = int((time.monotonic() - self._stopped_at) * 1000)
            self._stopped_at = None
            self.drill.db.update_turn(self.drill.turns[-1]["id"], reply_latency_ms=ms)
        if isinstance(frame, ProposedUserStartedSpeakingFrame):
            self._turn_text = ""
        if isinstance(frame, ProposedUserStoppedSpeakingFrame):
            self._stopped_at = time.monotonic()
        if self.drill.ended and isinstance(
            frame, (ProposedUserStartedSpeakingFrame, ProposedUserStoppedSpeakingFrame, TranscriptionFrame, InterimTranscriptionFrame)
        ):
            return
        if isinstance(frame, (TranscriptionFrame, InterimTranscriptionFrame)):
            # Checked against the whole turn, so a number read out in pieces still counts.
            whole = f"{self._turn_text} {frame.text}".strip()
            if isinstance(frame, TranscriptionFrame):
                self._turn_text = whole
            end = self.drill.scan(whole)
            if end:
                self.drill.note_final_words(whole)
                await self.gate.perform(end)
                return
            frame.text = self.drill.clean(frame.text)
            frame.result = None  # the raw provider message holds the unmasked text
        await self.push_frame(frame, direction)


class LineGuard(FrameProcessor):
    """Checks each sentence the model writes before it is spoken. Two sentences at most."""

    def __init__(self, drill: Drill, gate: DrillGate):
        super().__init__()
        self.drill, self.gate = drill, gate
        self._buffer, self._spoken = "", []
        self._closed = True
        self._watch: asyncio.Task | None = None

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if direction != FrameDirection.DOWNSTREAM:
            await self.push_frame(frame, direction)
        elif isinstance(frame, LLMContextFrame):
            return
        elif isinstance(frame, LLMFullResponseStartFrame):
            self._buffer, self._spoken, self._closed = "", [], False
            await self._stop_watch()
            self._watch = self.create_task(self._impatient())
            await self.push_frame(frame, direction)
        elif isinstance(frame, LLMTextFrame):
            if self._closed or self.drill.ended:
                return
            self._buffer += frame.text
            while not self._closed and (m := re.match(r"\s*[^।.!?]+[।.!?]+", self._buffer)):
                self._buffer = self._buffer[m.end():]
                await self._offer(m.group())
        elif isinstance(frame, LLMFullResponseEndFrame):
            if not self._closed and not self.drill.ended:
                if self._buffer.strip():
                    await self._offer(self._buffer)
                if not self._spoken:
                    await self._speak_fallback()
            await self._finish()
            await self.push_frame(frame, direction)
        elif isinstance(frame, InterruptionFrame):
            await self._finish()
            await self.push_frame(frame, direction)
        else:
            await self.push_frame(frame, direction)

    async def _offer(self, sentence: str):
        sentence = sentence.strip()
        if self.drill.approve(sentence):
            await self._stop_watch()
            self._spoken.append(sentence)
            await self.push_frame(LLMTextFrame(sentence + " "))
            self._closed = len(self._spoken) >= 2
        elif not self._spoken:
            await self._speak_fallback()
        else:
            self._closed = True

    async def _speak_fallback(self):
        self._closed = True
        if self.gate.pending:
            self._spoken = [self.gate.pending.fallback.text]
            await self.push_frame(LLMTextFrame(self._spoken[0]))

    async def _impatient(self):
        await asyncio.sleep(MODEL_PATIENCE)
        self._watch = None
        if not self._spoken and not self.drill.ended:
            await self._speak_fallback()
            await self.push_frame(LLMFullResponseEndFrame())
            await self._finish()

    async def _stop_watch(self):
        if self._watch:
            task, self._watch = self._watch, None
            await self.cancel_task(task)

    async def _finish(self):
        await self._stop_watch()
        self._closed = True
        if self._spoken and not self.drill.ended:
            text, fallback = " ".join(self._spoken), self.gate.pending.fallback if self.gate.pending else None
            self.drill.caller_said(text, fallback.en if fallback and fallback.text == text else None)
        self._spoken, self._buffer = [], ""

    async def cleanup(self):
        await self._stop_watch()
        await super().cleanup()


def _last_user_text(context: LLMContext) -> str:
    for message in reversed(context.get_messages()):
        if isinstance(message, dict) and message.get("role") == "user":
            content = message["content"]
            return content if isinstance(content, str) else " ".join(p.get("text", "") for p in content)
    return ""

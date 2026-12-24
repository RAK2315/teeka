"""Pipecat stand-ins for Sarvam speech and chat, for running the real pipeline offline."""

import asyncio

from pipecat.frames.frames import (
    BotStartedSpeakingFrame, BotStoppedSpeakingFrame, Frame, LLMContextFrame, LLMFullResponseEndFrame,
    LLMFullResponseStartFrame, LLMTextFrame, ProposedUserStartedSpeakingFrame, ProposedUserStoppedSpeakingFrame,
    TranscriptionFrame, TTSAudioRawFrame,
)
from pipecat.processors.frame_processor import FrameDirection, FrameProcessor
from pipecat.services.settings import TTSSettings
from pipecat.services.tts_service import TTSService
from pipecat.utils.time import time_now_iso8601

from mock.rest import SECONDS_PER_CHAR
from mock.script import R, reply_key


class MockSTT(FrameProcessor):
    """Ignores the microphone. Answers with canned replies once the caller stops talking."""

    def __init__(self, drill, persona: str):
        super().__init__()
        self.drill, self.persona = drill, persona
        self._state, self._in_state = None, 0
        self._task: asyncio.Task | None = None

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, BotStartedSpeakingFrame):
            await self._cancel()
        if isinstance(frame, BotStoppedSpeakingFrame) and not self.drill.ended:
            await self._cancel()
            self._task = self.create_task(self._reply())
        await self.push_frame(frame, direction)

    async def _reply(self):
        d = self.drill
        if d.state != self._state:
            self._state, self._in_state = d.state, 0
        key = reply_key(self.persona, d.scenario.id, d.state, len(d.turns), self._in_state)
        if key:
            self._in_state += 1
            await asyncio.sleep(1.0)
            await self.say(R[key][0][d.language[:2]])
        self._task = None

    async def say(self, text: str):
        await self.broadcast_frame(ProposedUserStartedSpeakingFrame)
        await asyncio.sleep(len(text) * SECONDS_PER_CHAR * 0.8)
        await self.broadcast_frame(ProposedUserStoppedSpeakingFrame)
        await self.push_frame(TranscriptionFrame(text, "", time_now_iso8601(), finalized=True))

    async def _cancel(self):
        if self._task:
            task, self._task = self._task, None
            await self.cancel_task(task)

    async def cleanup(self):
        await self._cancel()
        await super().cleanup()


class MockLLM(FrameProcessor):
    def __init__(self, client):
        super().__init__()
        self._client = client

    async def process_frame(self, frame: Frame, direction: FrameDirection):
        await super().process_frame(frame, direction)
        if isinstance(frame, LLMContextFrame) and direction == FrameDirection.DOWNSTREAM:
            system, user = (m["content"] for m in frame.context.get_messages())
            await self.push_frame(LLMFullResponseStartFrame())
            for word in (await self._client.chat(system, user)).split(" "):
                await self.push_frame(LLMTextFrame(word + " "))
            await self.push_frame(LLMFullResponseEndFrame())
            return
        await self.push_frame(frame, direction)


class MockTTS(TTSService):
    """Silence of the right length."""

    def __init__(self, **kw):
        super().__init__(push_start_frame=True, push_stop_frames=True, stop_frame_timeout_s=0.3,
                         settings=TTSSettings(model="mock", voice="mock", language=None), **kw)

    def can_generate_metrics(self) -> bool:
        return False

    async def run_tts(self, text: str, context_id: str):
        chunk = self.sample_rate // 10
        for _ in range(max(1, int(len(text) * SECONDS_PER_CHAR * 10))):
            yield TTSAudioRawFrame(b"\0\0" * chunk, self.sample_rate, 1, context_id=context_id)

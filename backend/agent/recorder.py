"""Records a call for the offline replay. Off unless TEEKA_RECORD=1."""

import json
import os
import shutil
import wave

from loguru import logger

from db import DATA


class Recorder:
    @classmethod
    def if_enabled(cls, drill):
        return cls(drill) if os.getenv("TEEKA_RECORD") == "1" else None

    def __init__(self, drill):
        from pipecat.processors.audio.audio_buffer_processor import AudioBufferProcessor
        self.drill, self.events = drill, []
        self.processor = AudioBufferProcessor(sample_rate=24000, num_channels=1)
        self._pcm = b""

        @self.processor.event_handler("on_audio_data")
        async def on_audio_data(_, audio, sample_rate, channels):
            self._pcm += audio

    async def start(self):
        await self.processor.start_recording()

    def save(self):
        if self.drill.ended.reason.startswith("credential"):
            logger.info("recording discarded: a number was spoken")
            return
        folder = DATA / "recordings" / self.drill.sid
        folder.mkdir(parents=True, exist_ok=True)
        with wave.open(str(folder / "audio.wav"), "wb") as w:
            w.setnchannels(1), w.setsampwidth(2), w.setframerate(24000)
            w.writeframes(self._pcm)
        (folder / "events.json").write_text(json.dumps(self.events, ensure_ascii=False, indent=1), encoding="utf-8")

    @staticmethod
    def delete(sid: str):
        shutil.rmtree(DATA / "recordings" / sid, ignore_errors=True)

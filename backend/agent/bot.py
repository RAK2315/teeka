"""Builds and runs one call."""

import asyncio

from fastapi import WebSocket
from loguru import logger
from pipecat.pipeline.pipeline import Pipeline
from pipecat.pipeline.worker import PipelineParams, PipelineWorker, ProcessorUnusablePolicy
from pipecat.processors.aggregators.llm_context import LLMContext
from pipecat.processors.aggregators.llm_response_universal import LLMContextAggregatorPair, LLMUserAggregatorParams
from pipecat.processors.frameworks.rtvi import RTVIObserverParams, RTVIServerMessageFrame
from pipecat.runner.types import SmallWebRTCRunnerArguments
from pipecat.runner.utils import create_transport
from pipecat.serializers.protobuf import ProtobufFrameSerializer
from pipecat.transports.websocket.fastapi import FastAPIWebsocketParams, FastAPIWebsocketTransport
from pipecat.turns.user_start import ExternalUserTurnStartStrategy
from pipecat.turns.user_stop import ExternalUserTurnStopStrategy
from pipecat.turns.user_turn_strategies import UserTurnStrategies
from pipecat.workers.runner import WorkerRunner

from agent import family_voice
from agent.engine import CAP_SECONDS, WRAP_UP_SECONDS, Drill
from agent.processors import DrillGate, LineGuard, SafetyTap
from agent.recorder import Recorder
from agent.services import build
from agent.trace import Trace


async def _transport(connection):
    """WebRTC on your own computer. A plain WebSocket when hosted, which needs no relay server."""
    if not isinstance(connection, WebSocket):
        return await create_transport(SmallWebRTCRunnerArguments(webrtc_connection=connection))
    return FastAPIWebsocketTransport(connection, FastAPIWebsocketParams(
        audio_in_enabled=True, audio_out_enabled=True, serializer=ProtobufFrameSerializer(), session_timeout=CAP_SECONDS + 15))


async def run_call(connection, drill: Drill, *, clips=None, persona="wavering", typing=False):
    """`typing`: the person has no microphone and types every reply, so they get longer before a silence counts."""
    transport = await _transport(connection)
    persona = "silent" if typing else persona  # in mock mode, nobody else answers for them
    stt, llm, tts, settings_for_voice = build(drill, clips=clips, persona=persona)
    gate = DrillGate(drill, settings_for_voice)
    recorder = Recorder.if_enabled(drill)
    trace = Trace.if_enabled(drill, gate)

    # No VAD analyzer: Sarvam's server-side VAD decides turns, and its docs say adding one gets in the way.
    user, assistant = LLMContextAggregatorPair(
        LLMContext(),
        user_params=LLMUserAggregatorParams(
            user_turn_strategies=UserTurnStrategies(
                start=[ExternalUserTurnStartStrategy()],
                stop=[ExternalUserTurnStopStrategy(timeout=0.2, wait_for_transcript=True)],
            ),
            user_idle_timeout=35.0 if typing else 12.0,
            user_turn_stop_timeout=3.0,
        ),
    )
    tap = SafetyTap(drill, gate)
    steps = [transport.input(), stt, tap, user, gate, llm, LineGuard(drill, gate), tts, transport.output()]
    if recorder:
        steps.append(recorder.processor)
    worker = PipelineWorker(
        Pipeline([*steps, assistant]),
        params=PipelineParams(audio_in_sample_rate=16000, audio_out_sample_rate=24000, enable_metrics=True),
        observers=[trace] if trace else [],
        processor_unusable_policy=ProcessorUnusablePolicy.END,
        # The browser only gets text that has been through the number mask, as our own messages.
        rtvi_observer_params=RTVIObserverParams(
            bot_output_enabled=False, bot_llm_enabled=False, bot_tts_enabled=False, user_llm_enabled=False,
            user_transcription_enabled=False, user_input_enabled=False, metrics_enabled=False,
        ),
    )

    sends: set[asyncio.Task] = set()

    def emit(event: dict):
        event = {**event, "t": int(drill.elapsed() * 1000)}
        if recorder:
            recorder.events.append(event)
        task = asyncio.create_task(worker.queue_frame(RTVIServerMessageFrame(data=event)))
        sends.add(task)
        task.add_done_callback(sends.discard)

    drill.emit = emit
    begun = False

    @worker.rtvi.event_handler("on_client_ready")
    async def on_client_ready(rtvi):
        nonlocal begun
        if not begun:
            begun = True
            if recorder:
                await recorder.start()
            await gate.perform(drill.start())
            sends.add(asyncio.create_task(enforce_cap()))

    @worker.rtvi.event_handler("on_client_message")
    async def on_client_message(rtvi, message):
        if message.type == "stop":
            await gate.perform(drill.stop())
        elif message.type == "say":
            await tap.typed(str((message.data or {}).get("text", "")))

    @user.event_handler("on_user_turn_idle")
    async def on_user_turn_idle(aggregator):
        await gate.perform(drill.on_silence())

    @assistant.event_handler("on_assistant_turn_stopped")
    async def on_assistant_turn_stopped(aggregator, message):
        # Cut off mid-line: the report should quote what was heard, not what was planned.
        if message.interrupted and message.content and drill.caller_line.text.startswith(message.content.strip()):
            drill.caller_line = type(drill.caller_line)(message.content.strip(), drill.caller_line.en)

    @transport.event_handler("on_client_disconnected")
    async def on_client_disconnected(transport, client):
        drill.disconnected()
        await worker.cancel()

    async def enforce_cap():
        await asyncio.sleep(WRAP_UP_SECONDS)
        await gate.perform(drill.stop("timeout"))
        await asyncio.sleep(CAP_SECONDS - WRAP_UP_SECONDS)
        await worker.cancel(reason="three minute cap")

    runner = WorkerRunner(handle_sigint=False)
    try:
        await runner.add_workers(worker)
        await runner.run()
    finally:
        for task in list(sends):
            task.cancel()
        drill.disconnected()
        await drill.settle()
        if recorder:
            recorder.save()
        if trace:
            trace.save()
        if clips is not None:
            await family_voice.cleanup(drill.sid, drill.client, drill.db)
        logger.info(f"drill {drill.sid[:8]} ended: {drill.ended.reason}, {len(drill.turns)} turns, {drill.elapsed():.0f}s")

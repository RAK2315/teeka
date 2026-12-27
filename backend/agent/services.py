"""Speech services: real Sarvam ones, or mocks with the same place in the pipeline."""

import config
from voices import CALLER_ROLE, PACE, voice_for


# How long a silence ends the person's turn. Sarvam's default is 1000; shorter answers sooner but cuts in on slow speakers.
PAUSE_MS = 700


def tts_settings(language: str, scenario: str, speaker: str):
    from pipecat.services.sarvam.tts import SarvamTTSService
    role = CALLER_ROLE[scenario] if speaker == "caller" else speaker
    return SarvamTTSService.Settings(
        model="bulbul:v4-flash",  # leave this out and it can fall back to v3, whose voices differ
        voice=voice_for(language, scenario, speaker),
        language=language,
        pace=PACE.get(role, 1.0),
        min_buffer_size=30,
    )


def build(drill, *, clips: dict[str, bytes] | None = None, persona: str = "wavering"):
    """Returns (stt, llm, tts, settings_for_voice)."""
    language, scenario = drill.language, drill.scenario.id
    if config.is_mock():
        from mock.services import MockLLM, MockSTT, MockTTS
        tts = MockTTS(sample_rate=24000)
        if clips is not None:
            from agent.family_voice import ClipTTS
            tts = ClipTTS(clips, sample_rate=24000)
        return MockSTT(drill, persona), MockLLM(drill.client), tts, lambda speaker: None

    from pipecat.services.sarvam.llm import SarvamLLMService
    from pipecat.services.sarvam.stt import SarvamRealtimeSTTService
    from pipecat.services.sarvam.tts import SarvamTTSService

    stt = SarvamRealtimeSTTService(
        api_key=config.api_key(),
        endpointing="vad",
        sample_rate=16000,
        keepalive_timeout=4, keepalive_interval=2,  # somebody who types sends no sound at all
        settings=SarvamRealtimeSTTService.Settings(
            model="saaras:v4", mode="transcribe", stream_type="fast",
            language="or-IN" if language == "od-IN" else language,  # the realtime endpoint alone spells Odia this way
            silence_duration_ms=PAUSE_MS,
        ),
    )
    llm = SarvamLLMService(
        api_key=config.api_key(),
        # The system message changes every turn, so DrillGate sends it in the context instead.
        # No reasoning_effort: this model does not reason, and Pipecat refuses every request that sets it.
        settings=SarvamLLMService.Settings(model="sarvam-105b-conversations", max_tokens=120),
    )
    if clips is not None:
        from agent.family_voice import ClipTTS
        return stt, llm, ClipTTS(clips, sample_rate=24000), lambda speaker: None
    tts = SarvamTTSService(api_key=config.api_key(), sample_rate=24000, settings=tts_settings(language, scenario, "caller"))
    return stt, llm, tts, lambda speaker: tts_settings(language, scenario, speaker)

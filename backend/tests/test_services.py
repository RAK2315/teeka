"""The live services accept their own settings. Built with a fake key; nothing is sent."""
import asyncio
from types import SimpleNamespace

import pytest

from agent.services import build, tts_settings
from scenarios.definitions import LANGUAGES, SCENARIOS


def test_live_model_settings_are_accepted(monkeypatch):
    monkeypatch.setenv("TEEKA_MOCK", "0")
    monkeypatch.setenv("SARVAM_API_KEY", "not-a-key")
    drill = SimpleNamespace(language="hi-IN", scenario=SimpleNamespace(id="digital_arrest"))

    async def check():
        _, llm, _, _ = build(drill)
        assert llm._settings.model == "sarvam-105b-conversations"
        params = {"messages": [{"role": "user", "content": "x"}], "tools": [], "tool_choice": None}
        assert llm._check_capability_support() is None
        sent = llm.build_chat_completion_params(params)
        assert "reasoning_effort" not in sent and sent["max_tokens"] == 120

    asyncio.run(check())


@pytest.mark.parametrize("scenario", SCENARIOS)
def test_every_live_call_has_its_voices(scenario):
    for language in LANGUAGES:
        for speaker in {s.speaker for s in SCENARIOS[scenario].states.values()} | {"guide"}:
            assert tts_settings(language, scenario, speaker).voice

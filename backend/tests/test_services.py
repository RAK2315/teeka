"""The live services accept their own settings. Built with a fake key; nothing is sent."""
import asyncio
from types import SimpleNamespace

from agent.services import build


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

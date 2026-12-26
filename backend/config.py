import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parent.parent / ".env")


def is_mock() -> bool:
    """Mock unless TEEKA_MOCK=0 is set, so a missing .env never spends credits."""
    return os.getenv("TEEKA_MOCK", "1") != "0"


def api_key() -> str:
    key = os.getenv("SARVAM_API_KEY", "")
    if not key:
        raise RuntimeError("SARVAM_API_KEY is not set in .env (needed because TEEKA_MOCK=0)")
    return key


def is_public() -> bool:
    """TEEKA_PUBLIC=1 on the hosted server: WebSocket calls, daily limits, and transcripts deleted within the hour."""
    return os.getenv("TEEKA_PUBLIC") == "1"


def origins() -> list[str]:
    """The sites allowed to use a hosted server from the browser."""
    return [o.strip() for o in os.getenv("TEEKA_ORIGINS", "https://teeka-scam-drill.vercel.app").split(",") if o.strip()]


SCOUT_AGENT = "01MARSDVK99Z0WZ5DQHQT5YZBP"  # made by tools/make_scout.py. Not a secret: it only answers to the key of the account that made it.


def scout_agent() -> str:
    return os.getenv("TEEKA_SCOUT_AGENT", SCOUT_AGENT)


def helper() -> dict | None:
    """The Voice Agents helper, once its four values are in .env. Off in mock mode, because every call to it is real."""
    ours = {k: os.getenv(f"VOICE_AGENT_{k.upper()}", "").strip() for k in ("key", "org", "workspace", "app")}
    return ours if all(ours.values()) and not is_mock() else None

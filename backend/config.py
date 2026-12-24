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

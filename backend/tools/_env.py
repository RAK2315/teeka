"""Shared start-up for the tools that call the real Sarvam API."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.stdout.reconfigure(encoding="utf-8")

import config  # noqa: E402
from sarvam_rest import SarvamREST  # noqa: E402

ROOT = Path(__file__).resolve().parents[2]


def client() -> SarvamREST:
    try:
        config.api_key()
    except RuntimeError as e:
        sys.exit(str(e))
    return SarvamREST()

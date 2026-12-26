"""Teeka.

  python backend/main.py                      start the app on http://localhost:7860
  python backend/main.py drill [options]      run a mock drill in the terminal
"""

import argparse
import asyncio
import os
import sys

from loguru import logger

# INFO, not DEBUG: Pipecat logs transcripts and spoken text at DEBUG.
logger.remove()
logger.add(sys.stderr, level="INFO")

import config  # noqa: E402


def main():
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    from mock.script import PERSONAS
    from scenarios.definitions import LANGUAGES, SCENARIOS

    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("command", nargs="?", choices=["serve", "drill"], default="serve")
    p.add_argument("--scenario", choices=SCENARIOS, default="digital_arrest")
    p.add_argument("--language", choices=LANGUAGES, default="hi-IN")
    p.add_argument("--persona", choices=PERSONAS, default="compliant")
    p.add_argument("--port", type=int, default=int(os.getenv("PORT", "7860")))
    a = p.parse_args()

    if a.command == "drill":
        if not config.is_mock():
            sys.exit("The terminal drill only runs in mock mode. Set TEEKA_MOCK=1.")
        from mock.terminal import run
        drill, path = asyncio.run(run(a.scenario, a.language, a.persona))
        print(f"\nstates: {' > '.join(path)}   ended: {drill.ended.reason}   turns: {len(drill.turns)}")
        return

    import uvicorn

    from api.app import app
    uvicorn.run(app, host="0.0.0.0" if config.is_public() else "127.0.0.1", port=a.port, log_level="warning")


if __name__ == "__main__":
    main()

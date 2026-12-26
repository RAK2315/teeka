"""What a hosted copy lets strangers spend. Counts are in memory, per day in India. Off when Teeka runs locally."""

import hmac
import os
from collections import Counter
from datetime import datetime, timedelta, timezone

from fastapi import HTTPException, Request

import config

INDIA = timezone(timedelta(hours=5, minutes=30))


def _limit(name: str, default: int) -> int:
    return int(os.getenv(f"TEEKA_{name}", default))


PER_VISITOR = {"drill": 5, "check": 8, "speak": 8, "help": 2}
PER_DAY = {"drill": _limit("DRILLS_PER_DAY", 40), "check": _limit("CHECKS_PER_DAY", 60), "speak": 60, "help": _limit("HELP_PER_DAY", 8)}  # a helper call can last five minutes
JUDGE_PER_DAY = _limit("JUDGE_PER_DAY", 40)  # a separate allowance, so a busy day never locks the judges out
AT_ONCE = _limit("CALLS_AT_ONCE", 2)  # the free server has a tenth of a processor

_used: Counter = Counter()
_day = None


def visitor(request) -> str:
    # The host's proxy sets cf-connecting-ip itself. The first x-forwarded-for entry can be made up by the visitor.
    return request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "?")


def is_judge(request) -> bool:
    code = os.getenv("TEEKA_JUDGE_CODE", "")
    return bool(code) and hmac.compare_digest(request.headers.get("x-teeka-judge", "").encode(), code.encode())


def spend(request: Request, kind: str):
    """Count one use, or refuse it."""
    global _day
    if not config.is_public():
        return
    today = datetime.now(INDIA).date()
    if today != _day:
        _day = today
        _used.clear()
    if is_judge(request):
        limits = [((kind, "judge"), PER_DAY[kind] if kind == "help" else JUDGE_PER_DAY)]
    else:
        limits = [((kind, "all"), PER_DAY[kind]), ((kind, visitor(request)), PER_VISITOR[kind])]
    if any(_used[key] >= most for key, most in limits):
        raise HTTPException(429, "limit")
    for key, _ in limits:
        _used[key] += 1

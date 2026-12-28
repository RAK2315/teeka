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


PER_VISITOR = {"drill": 8, "check": 8, "speak": 8, "help": 2}
PER_DAY = {"drill": _limit("CALLS_PER_DAY", 40), "check": _limit("CHECKS_PER_DAY", 60), "speak": 60, "help": _limit("HELP_PER_DAY", 8)}  # a helper call can last five minutes
JUDGE_PER_DAY = _limit("JUDGE_PER_DAY", 40)  # a separate allowance, so a busy day never locks the judges out
AT_ONCE = _limit("CALLS_AT_ONCE", 2)  # the free server has a tenth of a processor

FALSE_STARTS = 10  # calls given back to one visitor in a day, so that hanging up at once is not a way round the limit

_used: Counter = Counter()
_tickets: dict[str, dict] = {}  # drills agreed to, by session: what each one counts against, and whether it is counted now
_day = None


def visitor(request) -> str:
    # The host's proxy sets cf-connecting-ip itself. The first x-forwarded-for entry can be made up by the visitor.
    return request.headers.get("cf-connecting-ip") or (request.client.host if request.client else "?")


def is_judge(request) -> bool:
    code = os.getenv("TEEKA_JUDGE_CODE", "")
    return bool(code) and hmac.compare_digest(request.headers.get("x-teeka-judge", "").encode(), code.encode())


def spend(request: Request, kind: str):
    """Count one use, or refuse it."""
    if config.is_public():
        _count(_limits(request, kind))


def _limits(request, kind: str) -> list:
    if is_judge(request):
        return [((kind, "judge"), PER_DAY[kind] if kind == "help" else JUDGE_PER_DAY)]
    return [((kind, "all"), PER_DAY[kind]), ((kind, visitor(request)), PER_VISITOR[kind])]


def _count(limits: list):
    global _day
    today = datetime.now(INDIA).date()
    if today != _day:
        _day = today
        _used.clear()
    if any(_used[key] >= most for key, most in limits):
        raise HTTPException(429, "limit")
    for key, _ in limits:
        _used[key] += 1


def _uncount(ticket: dict):
    """Give a use back. One from yesterday is not today's to give."""
    if ticket["counted"] and ticket["day"] == _day:
        for key, _ in ticket["limits"]:
            _used[key] = max(0, _used[key] - 1)
    ticket["counted"] = False


def agree(request: Request, sid: str):
    """Count a drill when somebody agrees to it. An earlier one that they never answered stops counting."""
    if not config.is_public():
        return
    limits = _limits(request, "drill")
    for other in _tickets.values():
        if not other["started"] and other["limits"] == limits:
            _uncount(other)
    _count(limits)
    _tickets[sid] = {"limits": limits, "counted": True, "started": False, "day": _day}


def answer(sid: str):
    """The call begins. If a later call took its place in the count, it is counted again, or refused."""
    ticket = _tickets.get(sid)
    if ticket:
        if not ticket["counted"]:
            _count(ticket["limits"])
            ticket["day"] = _day
        ticket.update(counted=True, started=True)


def finish(sid: str, false_start: bool):
    """The call is over. One that ended before it got going is given back."""
    ticket = _tickets.pop(sid, None)
    if not ticket or not false_start:
        return
    key = ("false start", ticket["limits"][-1][0])
    if _used[key] < FALSE_STARTS:
        _used[key] += 1
        _uncount(ticket)


def forget(sid: str):
    """The drill is gone. If nobody ever answered it, it does not count."""
    ticket = _tickets.pop(sid, None)
    if ticket and not ticket["started"]:
        _uncount(ticket)

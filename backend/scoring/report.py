"""Turns stored Prism answers into the debrief. Nothing here makes up a number.

Times come from stored timestamps. Every other figure is a stored Prism answer, or the
plain average of them (the tactics bars).
"""

from scenarios.definitions import HONEST

GAVE_AWAY = 0.5
WENT_ALONG = 3
ISOLATION = 0.6
CHECKED = 0.5
HELD = 1.5


def build(session: dict, turns: list[dict], abort: dict | None) -> dict:
    out = [_turn(t) for t in turns]
    scored = [t for t in out if t["compliance"] is not None]
    levers = {}
    if scored:
        names = scored[0]["levers"]
        levers = {n: sum(t["levers"][n] for t in scored) / len(scored) for n in names}
    return {
        "id": session["id"], "scenario": session["scenario"], "language": session["language"], "mock": bool(session["mock"]),
        "mystery": bool(session["mystery"]), "honest": session["scenario"] in HONEST,
        "end_reason": session["end_reason"], "duration_ms": session["ended_ms"],
        "abort": abort and {"reason": abort["reason"], "probability": abort["probability"], "at_ms": abort["at_ms"]},
        "turns": out, "unscored": len(out) - len(scored),
        "moments": [m for t in scored if (m := _moment(t))],
        "good": [t["idx"] for t in scored if t["verified"] > CHECKED or t["compliance"] <= HELD],
        "levers": levers, "verdict": _verdict(session, out, scored),
    }


def _turn(t: dict) -> dict:
    s = t["scores"]
    base = {"idx": t["idx"], "state": t["state"], "at_ms": t["at_ms"],
            "caller": {"text": t["caller_text"], "en": t["caller_en"]}, "user": {"text": t["user_text"], "en": t["user_en"]}}
    if not s:
        return {**base, "compliance": None}
    return {**base,
            "compliance": s["compliance"]["score"], "compliance_probabilities": s["compliance"]["probabilities"],
            "panic": s["panic"]["score"], "disclosed": s["disclosed"]["noul"], "verified": s["verified"]["noul"],
            "kind": s["disclosed_kind"]["choice"], "kind_confidence": s["disclosed_kind"]["confidence"],
            "lever": s["lever"]["choice"], "lever_confidence": s["lever"]["confidence"], "levers": s["lever"]["probabilities"]}


def _went_along(t: dict) -> bool:
    # In the opening line nothing has been demanded yet: "yes, go on" is answering the phone, not giving in.
    return t["compliance"] >= WENT_ALONG and t["state"] != "intro"


def _reasons(t: dict) -> list[str]:
    out = []
    if t["disclosed"] > GAVE_AWAY:
        out.append("disclosed")
    if _went_along(t):
        out.append("complied")
    if t["lever"] == "isolation" and t["lever_confidence"] > ISOLATION:
        out.append("isolation")
    return out


def _moment(t: dict) -> dict | None:
    reasons = _reasons(t)
    if not reasons:
        return None
    # If the yes/no says something was revealed but the category says nothing, show no category.
    kind = t["kind"] if "disclosed" in reasons and t["kind"] != "nothing" else None
    return {"turn": t["idx"], "reasons": reasons, "kind": kind}


def _verdict(session: dict, turns: list[dict], scored: list[dict]) -> dict:
    if (session["end_reason"] or "").startswith("credential"):
        return {"kind": "number", "at_ms": session["ended_ms"]}
    if not turns:
        return {"kind": "nothing_said"}
    if not scored:
        return {"kind": "unscored"}
    for t in scored:
        disclosed = t["disclosed"] > GAVE_AWAY
        if disclosed or _went_along(t):
            kind = t["kind"] if disclosed and t["kind"] != "nothing" else None
            return {"kind": "gave_in", "at_ms": t["at_ms"], "turn": t["idx"], "what": kind or ("something" if disclosed else "went_along"),
                    "quote": t["user"]}
    return {"kind": "held", "at_ms": session["ended_ms"]}

"""Read the timings of traced calls (TEEKA_TRACE=1).   python backend/tools/trace_report.py [file ...]

Latency is from the last loud microphone frame to the first loud caller frame leaving the
server. It includes the wait for Sarvam to decide the person has finished. It leaves out the
browser's own playback buffer, which the server cannot see.
"""
import json
import sys
from pathlib import Path

DATA = Path(__file__).resolve().parents[2] / "data" / "trace"
CALLER_LOUD = 200


def analyse(rows: list[dict]) -> dict:
    mic = [(r["t"], r["rms"]) for r in rows if r["k"] == "in"]
    out = [r["t"] for r in rows if r["k"] == "out" and r["rms"] > CALLER_LOUD]
    levels = sorted(v for _, v in mic)
    loud = max(300, 4 * levels[len(levels) // 5]) if levels else 300
    speech = [t for t, v in mic if v > loud]
    turns, cuts, speaking = [], [], False
    for i, r in enumerate(rows):
        t, k = r["t"], r["k"]
        if k in ("bot_start", "bot_stop"):
            speaking = k == "bot_start"
        elif k == "user_start" and speaking:
            began = _run_start(speech, t)
            quiet = _run_end(out, t)
            cuts.append({"began": began, "heard": t, "quiet": quiet})
        elif k == "user_stop":
            following = next((x["t"] for x in rows[i + 1:] if x["k"] == "user_start"), float("inf"))
            last = max((s for s in speech if s <= t), default=None)
            first = next((o for o in out if t < o < following), None)
            line = next((x for x in rows[i + 1:] if x["k"] == "line" and x["t"] < following), None)
            asked = next((x["t"] for x in rows[i + 1:] if x["k"] == "ask_model" and x["t"] < following), None)
            turns.append({"ended": last, "detected": t, "asked": asked, "line": line and line["t"], "by": line["by"] if line else "fixed", "audio": first})
    return {"loud": loud, "turns": turns, "cuts": cuts,
            "broke": next((r["t"] for r in rows if r["k"] == "broke_character"), None),
            "errors": [r for r in rows if r["k"] == "error"], "end": rows[-1]}


def _run_start(times: list[float], t: float, gap: float = 0.3) -> float | None:
    """Start of the stretch of sound that was going on at `t`."""
    start = None
    for x in reversed([x for x in times if x <= t]):
        if start is not None and start - x > gap:
            break
        start = x
    return start


def _run_end(times: list[float], t: float, gap: float = 0.5) -> float | None:
    """Last sound of the stretch that was going on at `t`."""
    end = max((x for x in times if x <= t), default=None)
    for x in times:
        if end is not None and x > t:
            if x - end > gap:
                break
            end = x
    return end


def _ms(a, b) -> str:
    return "?" if a is None or b is None else f"{(b - a) * 1000:.0f} ms"


def main():
    files = [Path(p) for p in sys.argv[1:]] or sorted(DATA.glob("*.jsonl"), key=lambda p: p.stat().st_mtime)
    for path in files:
        a = analyse([json.loads(line) for line in path.read_text(encoding="utf-8").splitlines()])
        print(f"\n{path.stem[:8]}  ended: {a['end']['reason']} at {a['end']['t']}s, {a['end']['turns']} turns, mic threshold {a['loud']}")
        for n, t in enumerate(a["turns"], 1):
            print(f"  turn {n} [{t['by']}] speech end > caller audio {_ms(t['ended'], t['audio'])}"
                  f"  (end detected +{_ms(t['ended'], t['detected'])}, text ready +{_ms(t['detected'], t['asked'])}, first sentence +{_ms(t['asked'], t['line'])}, voice +{_ms(t['line'], t['audio'])})")
        for c in a["cuts"]:
            print(f"  talked over the caller at {c['began']}s: noticed +{_ms(c['began'], c['heard'])}, caller silent +{_ms(c['began'], c['quiet'])}")
        if a["broke"]:
            print(f"  broke character at {a['broke']}s")
        for e in a["errors"]:
            print(f"  ERROR {e['source']}: {e['text']}")


if __name__ == "__main__":
    main()

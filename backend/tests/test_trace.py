import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
from trace_report import analyse


def test_latency_and_barge_in_come_from_sound_not_events():
    rows = []
    for i in range(500):  # 10 s in 20 ms frames
        t = i * 0.02
        rows.append({"t": t, "k": "in", "rms": 3000 if 1 <= t <= 2 or 5 <= t <= 6 else 20})
        rows.append({"t": t, "k": "out", "rms": 2000 if 3.2 <= t <= 5.4 else 0})
    rows += [{"t": 1.1, "k": "user_start"}, {"t": 2.5, "k": "user_stop"}, {"t": 2.6, "k": "ask_model"}, {"t": 2.9, "k": "line", "by": "model"},
             {"t": 3.0, "k": "bot_start"}, {"t": 5.3, "k": "user_start"}, {"t": 5.41, "k": "bot_stop"}]
    rows.sort(key=lambda r: r["t"])
    a = analyse([*rows, {"t": 10, "k": "end", "reason": "x", "turns": 1}])
    turn, cut = a["turns"][0], a["cuts"][0]
    assert abs(turn["audio"] - turn["ended"] - 1.2) < 0.03 and turn["by"] == "model"
    assert len(a["cuts"]) == 1 and abs(cut["began"] - 5) < 0.03 and abs(cut["quiet"] - 5.4) < 0.03

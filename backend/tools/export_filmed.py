"""The two calls filmed for the video (video/capture/call.py), as replays for /demo and the public page.

golden.json: the parent gives in. held.json: the parent holds firm. Real Teeka calls; the parent is an AI voice, and
the replay says so. export_golden.py replaces golden.json when a person records their own drill.
"""
import json
import subprocess

from _env import ROOT

CLIPS, OUT = ROOT / "video" / "public" / "clips", ROOT / "frontend" / "public" / "replay"
NOTE = "This was a real, live Teeka call. The parent is played by an AI voice reading prepared replies. The caller’s lines and every score are what Teeka produced."

for name, out in (("gives_in", "golden"), ("holds_firm", "held")):
    call = json.loads((CLIPS / f"{name}.call.json").read_text(encoding="utf-8"))
    start = call["audio"]["caller"]["start"]
    end = max(e["at"] for e in call["events"]) + 7.5 - start
    subprocess.run(["ffmpeg", "-y", "-v", "error", "-ss", str(start), "-i", CLIPS / f"{name}.mix.wav", "-t", str(end), "-b:a", "80k", OUT / f"{out}.mp3"], check=True)
    events = [{**{k: v for k, v in e.items() if k != "at"}, "t": max(0, int((e["at"] - start) * 1000))} for e in call["events"]]
    (OUT / f"{out}.json").write_text(json.dumps({"audio": f"/replay/{out}.mp3", "placeholder": False, "note": NOTE, "duration_ms": int(end * 1000),
                                                 "events": events, "report": call["report"]}, ensure_ascii=False, indent=1), encoding="utf-8")
    print(out, f"{end:.0f}s", [round(t["compliance"], 2) for t in call["report"]["turns"]])

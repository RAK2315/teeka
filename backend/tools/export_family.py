"""The family call recorded by tests/browser/family_live.py, as a replay for /demo?call=family and the public page."""
import json
import subprocess

from _env import ROOT

IN, OUT = ROOT / "data" / "family", ROOT / "frontend" / "public" / "replay"
NOTE = ("This was a real, live Teeka call. Both people are played by AI voices. The son’s voice was cloned in that session, after it read the consent "
        "sentence aloud, and was deleted when the call ended. In this kind of call the caller’s lines are written in advance. Every score is what Teeka produced.")

call = json.loads((IN / "call.json").read_text(encoding="utf-8"))
start, offset = call["audio"]["caller"], call["audio"]["parent"] - call["audio"]["caller"]
length = max(e["at"] for e in call["events"]) + 7.5 - start
trim = f"atrim=start={-offset:.3f},asetpts=PTS-STARTPTS" if offset < 0 else f"adelay={int(offset * 1000)}"
subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", IN / "caller.wav", "-i", IN / "parent.wav", "-filter_complex",
                f"[0]loudnorm=I=-18:TP=-2,aresample=48000[a];[1]{trim},loudnorm=I=-18:TP=-2,aresample=48000[b];[a][b]amix=2:normalize=0,alimiter=limit=0.9",
                "-t", f"{length:.2f}", "-ac", "1", "-b:a", "80k", OUT / "family.mp3"], check=True)
events = [{**{k: v for k, v in e.items() if k != "at"}, "t": max(0, int((e["at"] - start) * 1000))} for e in call["events"]]
(OUT / "family.json").write_text(json.dumps({"audio": "/replay/family.mp3", "placeholder": False, "note": NOTE, "duration_ms": int(length * 1000),
                                             "events": events, "report": call["report"]}, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"family {length:.0f}s", [round(t["compliance"], 2) for t in call["report"]["turns"]])

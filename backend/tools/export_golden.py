"""Turn a recorded drill into the offline replay behind /demo.

  TEEKA_RECORD=1 python backend/main.py       then run a drill in the browser
  python backend/tools/export_golden.py       exports the newest recording (or pass a session id)
"""

import json
import shutil
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from db import DATA, DB  # noqa: E402
from scoring.report import build  # noqa: E402

OUT = Path(__file__).resolve().parents[2] / "frontend" / "public" / "replay"


def main():
    folders = sorted((DATA / "recordings").glob("*"), key=lambda p: p.stat().st_mtime)
    sid = sys.argv[1] if len(sys.argv) > 1 else folders[-1].name if folders else sys.exit("no recordings found")
    folder, db = DATA / "recordings" / sid, DB()
    session = db.session(sid)
    report = build(session, db.turns(sid), db.abort(sid))
    OUT.mkdir(parents=True, exist_ok=True)
    for old in OUT.glob("golden.*"):
        old.unlink()
    if shutil.which("ffmpeg"):
        audio = "golden.mp3"
        subprocess.run(["ffmpeg", "-v", "error", "-y", "-i", str(folder / "audio.wav"), "-b:a", "64k", str(OUT / audio)], check=True)
    else:
        audio = "golden.wav"
        shutil.copy(folder / "audio.wav", OUT / audio)
    import wave
    with wave.open(str(folder / "audio.wav")) as w:
        duration = int(w.getnframes() / w.getframerate() * 1000)
    events = json.loads((folder / "events.json").read_text(encoding="utf-8"))
    (OUT / "golden.json").write_text(json.dumps(
        {"audio": f"/replay/{audio}", "placeholder": bool(session["mock"]), "duration_ms": duration, "events": events, "report": report},
        ensure_ascii=False, indent=1), encoding="utf-8")
    print(f"exported {sid}: {duration / 1000:.0f}s, {len(report['turns'])} turns, {'MOCK placeholder' if session['mock'] else 'live recording'}")


if __name__ == "__main__":
    main()

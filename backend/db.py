"""SQLite storage. One local file, deletable per session."""

import json
import os
import sqlite3
import time
import uuid
from pathlib import Path

DATA = Path(os.getenv("TEEKA_DATA", Path(__file__).resolve().parent.parent / "data"))

SCHEMA = """
CREATE TABLE IF NOT EXISTS sessions(
  id TEXT PRIMARY KEY, scenario TEXT NOT NULL, language TEXT NOT NULL, mock INTEGER NOT NULL,
  consent_at REAL, started_at REAL, ended_ms INTEGER, end_reason TEXT);
CREATE TABLE IF NOT EXISTS turns(
  id INTEGER PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
  idx INTEGER NOT NULL, state TEXT NOT NULL, caller_text TEXT NOT NULL, caller_en TEXT,
  user_text TEXT NOT NULL, user_en TEXT, at_ms INTEGER NOT NULL, reply_latency_ms INTEGER,
  UNIQUE(session_id, idx));
CREATE TABLE IF NOT EXISTS scores(
  turn_id INTEGER NOT NULL REFERENCES turns(id) ON DELETE CASCADE,
  question TEXT NOT NULL, answer TEXT NOT NULL, PRIMARY KEY(turn_id, question));
CREATE TABLE IF NOT EXISTS aborts(
  session_id TEXT PRIMARY KEY REFERENCES sessions(id) ON DELETE CASCADE,
  turn_idx INTEGER, reason TEXT NOT NULL, probability REAL, at_ms INTEGER NOT NULL);
CREATE TABLE IF NOT EXISTS voices(
  session_id TEXT PRIMARY KEY, voice_id TEXT, created_at REAL NOT NULL);
"""


class DB:
    def __init__(self, path: str | Path | None = None):
        if path is None:
            DATA.mkdir(parents=True, exist_ok=True)
            path = DATA / "teeka.db"
        self.c = sqlite3.connect(path, isolation_level=None, check_same_thread=False)
        self.c.row_factory = sqlite3.Row
        self.c.execute("PRAGMA foreign_keys=ON")
        self.c.execute("PRAGMA secure_delete=ON")  # deleted transcripts are overwritten, not just unlinked
        self.c.executescript(SCHEMA)
        if "mystery" not in {r["name"] for r in self.c.execute("PRAGMA table_info(sessions)")}:
            self.c.execute("ALTER TABLE sessions ADD COLUMN mystery INTEGER NOT NULL DEFAULT 0")
            self.c.execute("ALTER TABLE sessions ADD COLUMN created_at REAL")

    def create_session(self, scenario: str, language: str, mock: bool, mystery: bool = False) -> str:
        sid = uuid.uuid4().hex
        self.c.execute("INSERT INTO sessions(id,scenario,language,mock,mystery,created_at) VALUES(?,?,?,?,?,?)", (sid, scenario, language, int(mock), int(mystery), time.time()))
        return sid

    def session(self, sid: str) -> dict | None:
        row = self.c.execute("SELECT * FROM sessions WHERE id=?", (sid,)).fetchone()
        return dict(row) if row else None

    def consent(self, sid: str):
        self.c.execute("UPDATE sessions SET consent_at=? WHERE id=?", (time.time(), sid))

    def start(self, sid: str):
        self.c.execute("UPDATE sessions SET started_at=? WHERE id=?", (time.time(), sid))

    def end(self, sid: str, reason: str, at_ms: int):
        self.c.execute("UPDATE sessions SET end_reason=?, ended_ms=? WHERE id=? AND end_reason IS NULL", (reason, at_ms, sid))

    def add_turn(self, sid, idx, state, caller_text, caller_en, user_text, at_ms) -> int:
        return self.c.execute(
            "INSERT INTO turns(session_id,idx,state,caller_text,caller_en,user_text,at_ms) VALUES(?,?,?,?,?,?,?)",
            (sid, idx, state, caller_text, caller_en, user_text, at_ms)).lastrowid

    def update_turn(self, turn_id: int, **fields):
        for key in fields:
            assert key in ("caller_en", "user_en", "reply_latency_ms")
        self.c.execute(f"UPDATE turns SET {','.join(k + '=?' for k in fields)} WHERE id=?", (*fields.values(), turn_id))

    def add_scores(self, turn_id: int, answers: dict):
        # OR IGNORE: the session may have been deleted while Prism was answering.
        if self.c.execute("SELECT 1 FROM turns WHERE id=?", (turn_id,)).fetchone():
            self.c.executemany("INSERT OR REPLACE INTO scores VALUES(?,?,?)", [(turn_id, q, json.dumps(a)) for q, a in answers.items()])

    def add_abort(self, sid, turn_idx, reason, probability, at_ms):
        self.c.execute("INSERT OR IGNORE INTO aborts VALUES(?,?,?,?,?)", (sid, turn_idx, reason, probability, at_ms))

    def abort(self, sid) -> dict | None:
        row = self.c.execute("SELECT * FROM aborts WHERE session_id=?", (sid,)).fetchone()
        return dict(row) if row else None

    def turns(self, sid) -> list[dict]:
        out = []
        for row in self.c.execute("SELECT * FROM turns WHERE session_id=? ORDER BY idx", (sid,)).fetchall():
            turn = dict(row)
            turn["scores"] = {r["question"]: json.loads(r["answer"]) for r in self.c.execute("SELECT * FROM scores WHERE turn_id=?", (row["id"],))}
            out.append(turn)
        return out

    def delete(self, sid: str) -> bool:
        return self.c.execute("DELETE FROM sessions WHERE id=?", (sid,)).rowcount > 0

    def older_than(self, seconds: float) -> list[str]:
        return [r["id"] for r in self.c.execute("SELECT id FROM sessions WHERE created_at < ?", (time.time() - seconds,))]

    def save_voice(self, sid, voice_id):
        self.c.execute("INSERT OR REPLACE INTO voices VALUES(?,?,?)", (sid, voice_id, time.time()))

    def voice(self, sid) -> str | None:
        row = self.c.execute("SELECT voice_id FROM voices WHERE session_id=?", (sid,)).fetchone()
        return row["voice_id"] if row else None

    def all_voices(self) -> list[tuple[str, str]]:
        return [(r["session_id"], r["voice_id"]) for r in self.c.execute("SELECT * FROM voices")]

    def forget_voice(self, sid):
        self.c.execute("DELETE FROM voices WHERE session_id=?", (sid,))

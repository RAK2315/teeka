"""HTTP routes: sessions, the WebRTC handshake, reports, and the built frontend."""

import asyncio
import secrets
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request, WebSocket
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from loguru import logger
from pipecat.transports.smallwebrtc.request_handler import (
    IceCandidate, SmallWebRTCPatchRequest, SmallWebRTCRequest, SmallWebRTCRequestHandler,
)
from pydantic import BaseModel

import config
import scout
from agent import family_voice
from agent.bot import run_call
from agent.engine import Drill, Retry
from agent.recorder import Recorder
from api import check, helper, limits
from db import DB
from mock.script import PERSONAS
from sarvam_rest import get_client
from scenarios.definitions import HONEST, LANGUAGES, MYSTERY, MYSTERY_CALLS, SCENARIOS, STRAIN, Line
from scoring.report import build

ROOT = Path(__file__).resolve().parents[2]
DIST = ROOT / "frontend" / "dist"

# One SQLite connection, so every route that touches it is async: they all run on one thread.
db = DB()
webrtc = SmallWebRTCRequestHandler()
calls: dict[str, asyncio.Task] = {}
FALSE_START_MS = 20_000
retries: dict[str, Retry] = {}  # sessions that replay one moment of an earlier drill


@asynccontextmanager
async def lifespan(app):
    await family_voice.sweep(get_client(), db)
    logger.info(f"Teeka on http://localhost ({'mock' if config.is_mock() else 'LIVE'} mode)")
    tidy = asyncio.create_task(_forget_old()) if config.is_public() else None
    yield
    if tidy:
        tidy.cancel()
    for task in calls.values():
        task.cancel()
    await webrtc.close()


async def _forget_old():
    """A hosted server keeps a transcript for an hour at most, so its owner can read the report."""
    while True:
        for sid in db.older_than(3600):
            if sid not in calls:
                db.delete(sid)
                retries.pop(sid, None)
                limits.forget(sid)
        await asyncio.sleep(300)


app = FastAPI(title="Teeka", lifespan=lifespan, docs_url=None, redoc_url=None, openapi_url=None)
if config.is_public():
    app.add_middleware(CORSMiddleware, allow_origins=config.origins(), allow_methods=["*"], allow_headers=["*"])
app.include_router(check.router)
app.include_router(helper.router)


class NewSession(BaseModel):
    scenario: str
    language: str


class Consent(BaseModel):
    agreed: bool


def _session(sid: str) -> dict:
    session = db.session(sid)
    if not session:
        raise HTTPException(404, "no such session")
    return session


@app.head("/api/config", include_in_schema=False)  # uptime monitors ask this way
@app.get("/api/config")
async def get_config():
    return {"mock": config.is_mock(), "public": config.is_public(), "scenarios": [s for s in SCENARIOS if s not in HONEST] + [MYSTERY], "languages": LANGUAGES,
            "strain": STRAIN and {k: STRAIN[k] for k in ("name", "who", "source")},
            "helper": bool(config.helper()), "family": [] if config.is_public() else list(family_voice.SENTENCES), "personas": PERSONAS if config.is_mock() else []}


@app.get("/api/scams")
async def scams(language: str = "en-IN"):
    """What officials are warning about now, found by an agent at most once a day."""
    if language not in LANGUAGES:
        raise HTTPException(422, "unknown language")
    return await scout.latest(language, get_client())


@app.post("/api/sessions")
async def new_session(body: NewSession):
    mystery = body.scenario == MYSTERY
    if not mystery and (body.scenario not in SCENARIOS or body.scenario in HONEST) or body.language not in LANGUAGES:
        raise HTTPException(422, "unknown scenario or language")
    scenario = secrets.choice(MYSTERY_CALLS) if mystery else body.scenario
    return {"id": db.create_session(scenario, body.language, config.is_mock(), mystery)}


@app.post("/api/sessions/{sid}/consent")
async def consent(sid: str, body: Consent, request: Request):
    session = _session(sid)
    if not body.agreed:
        raise HTTPException(422, "consent was not given")
    if not session["consent_at"]:
        if config.is_public() and len(calls) >= limits.AT_ONCE:
            raise HTTPException(503, "busy")
        limits.agree(request, sid)
    db.consent(sid)
    return {"ok": True}


@app.post("/api/sessions/{sid}/offer")
async def offer(sid: str, request: Request, persona: str = "wavering", typing: bool = False):
    session = _session(sid)
    body = await request.json()
    renegotiating = bool(body.get("pc_id")) and sid in calls
    if not renegotiating:
        _may_start(session)

    async def begin(connection):
        _begin(session, connection, persona, typing)

    return await webrtc.handle_web_request(SmallWebRTCRequest.from_dict(body), begin)


def _may_start(session: dict):
    if not session["consent_at"]:
        raise HTTPException(403, "the drill cannot start without consent")
    if session["started_at"] or session["id"] in calls:
        raise HTTPException(409, "this drill has already been run")
    limits.answer(session["id"])


def _false_start(sid: str) -> bool:
    """Over within seconds, before the person said anything: a wrong press, or a connection that failed."""
    session = db.session(sid)
    return bool(session) and (session["ended_ms"] or 0) < FALSE_START_MS and not db.turns(sid)


def _begin(session: dict, connection, persona: str, typing: bool) -> asyncio.Task:
    sid = session["id"]
    clips = family_voice.clips(sid, session["language"]) if session["scenario"] == family_voice.SCENARIO else None
    drill = Drill(sid, session["scenario"], session["language"], get_client(), db, scripted=clips is not None, retry=retries.get(sid))
    task = asyncio.create_task(run_call(connection, drill, clips=clips, persona=persona if persona in PERSONAS else "wavering", typing=typing))
    calls[sid] = task
    task.add_done_callback(lambda t: (calls.pop(sid, None), limits.finish(sid, _false_start(sid)), _log_failure(t)))
    return task


@app.websocket("/api/sessions/{sid}/ws")
async def websocket(ws: WebSocket, sid: str, persona: str = "wavering", typing: bool = False):
    """The same call over a WebSocket, for the hosted copy. Consent and limits apply as before."""
    session = db.session(sid)
    if config.is_public() and ws.headers.get("origin") not in config.origins():
        return await ws.close(4403)
    if not session:
        return await ws.close(4404)
    try:
        _may_start(session)
    except HTTPException as e:
        return await ws.close(4000 + e.status_code)
    await ws.accept()
    await asyncio.wait([_begin(session, ws, persona, typing)])


@app.patch("/api/sessions/{sid}/offer")
async def ice(sid: str, request: Request):
    _session(sid)
    body = await request.json()
    await webrtc.handle_patch_request(SmallWebRTCPatchRequest(
        pc_id=body["pc_id"], candidates=[IceCandidate(**c) for c in body.get("candidates", [])]))
    return {"status": "success"}


def _log_failure(task: asyncio.Task):
    if not task.cancelled() and task.exception():
        logger.opt(exception=task.exception()).error("call failed")


@app.get("/api/sessions/{sid}/report")
async def report(sid: str):
    session = _session(sid)
    if sid in calls:
        # The call is over for the user, but the last scores may still be arriving.
        await asyncio.wait([calls[sid]], timeout=10)
        session = _session(sid)
    if not session["end_reason"]:
        raise HTTPException(409, "this drill has not finished")
    result = build(session, db.turns(sid), db.abort(sid))
    return {**result, "retry": retries[sid].before} if sid in retries else result


class Moment(BaseModel):
    turn: int


@app.post("/api/sessions/{sid}/retry")
async def retry(sid: str, body: Moment):
    """A new drill that is only the chosen moment. It needs its own consent, like any other."""
    session = _session(sid)
    turn = next((t for t in db.turns(sid) if t["idx"] == body.turn), None)
    if not session["end_reason"] or not turn or not turn["caller_text"]:
        raise HTTPException(422, "no such moment")
    if turn["state"] not in SCENARIOS[session["scenario"]].states:
        raise HTTPException(422, "no such moment")
    if session["scenario"] in HONEST:
        raise HTTPException(422, "no such moment")
    new = db.create_session(session["scenario"], session["language"], config.is_mock())
    before = next(t for t in build(session, db.turns(sid), None)["turns"] if t["idx"] == body.turn)
    retries[new] = Retry(turn["state"], Line(turn["caller_text"], turn["caller_en"] or ""), before)
    return {"id": new, "caller": before["caller"]}


@app.delete("/api/sessions/{sid}")
async def delete(sid: str):
    _session(sid)
    await family_voice.cleanup(sid, get_client(), db)
    Recorder.delete(sid)
    db.delete(sid)
    retries.pop(sid, None)
    return {"deleted": True}


@app.post("/api/sessions/{sid}/family/sentence")
async def family_sentence(sid: str):
    session = _session(sid)
    if config.is_public():  # a stranger's voice is never cloned on a shared server
        raise HTTPException(403, "not on a public server")
    if session["scenario"] != family_voice.SCENARIO:
        raise HTTPException(422, "only the family emergency drill can use a family voice")
    return {"sentence": family_voice.ask(sid, session["language"])}


@app.post("/api/sessions/{sid}/family/consent")
async def family_consent(sid: str, request: Request):
    session = _session(sid)
    wav = await request.body()
    if len(wav) > 10_000_000:
        raise HTTPException(413, "clip too large")
    try:
        await family_voice.prepare(sid, session["language"], wav, get_client(), db)
    except family_voice.ConsentError as e:
        raise HTTPException(422, str(e))
    except Exception as e:
        logger.error(f"voice preparation failed: {e}")
        raise HTTPException(502, "voice_failed")
    return {"ready": True}


@app.delete("/api/sessions/{sid}/family")
async def family_delete(sid: str):
    _session(sid)
    await family_voice.cleanup(sid, get_client(), db)
    return {"deleted": db.voice(sid) is None}


@app.get("/bare", include_in_schema=False)
def bare():
    return FileResponse(ROOT / "backend" / "api" / "bare.html")


if DIST.exists():
    app.mount("/assets", StaticFiles(directory=DIST / "assets"), name="assets")

    @app.get("/{path:path}", include_in_schema=False)
    def frontend(path: str):
        file = (DIST / path).resolve()
        return FileResponse(file if path and file.is_relative_to(DIST) and file.is_file() else DIST / "index.html")

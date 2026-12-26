"""Talk it through: a call with a calm helper built on Sarvam Voice Agents.

The browser talks to Sarvam directly. The only step that needs the key is asking for a single-use call address, so that
step happens here, always for our own agent, and is counted against the daily limits.
"""

import httpx
from fastapi import APIRouter, HTTPException, Request
from loguru import logger

import config
from api import limits

UPSTREAM = "https://apps.sarvam.ai/api/app-runtime"
router = APIRouter()
transport: httpx.AsyncBaseTransport | None = None  # tests put a stand-in here


@router.get("/api/helper/orgs/{org}/workspaces/{workspace}/apps/{agent}/url")
async def call_address(org: str, workspace: str, agent: str, request: Request) -> dict:
    """The SDK decides the shape of this path. What it puts in it is ignored, so nobody can start any other agent."""
    ours = config.helper()
    if not ours:
        raise HTTPException(404, "no helper here")
    limits.spend(request, "help")
    url = f"{UPSTREAM}/orgs/{ours['org']}/workspaces/{ours['workspace']}/apps/{ours['app']}/url"
    try:
        async with httpx.AsyncClient(transport=transport, timeout=15) as http:
            r = await http.get(url, params={"interaction_type": "call"}, headers={"X-API-Key": ours["key"]})
        r.raise_for_status()
        data = r.json()
        return {"url": data["url"], "reference_id": data["reference_id"]}
    except (httpx.HTTPError, ValueError, KeyError, TypeError) as e:
        status = e.response.status_code if isinstance(e, httpx.HTTPStatusError) else ""
        logger.warning(f"the helper could not start: {type(e).__name__} {status}")
        raise HTTPException(502, "helper unavailable") from None

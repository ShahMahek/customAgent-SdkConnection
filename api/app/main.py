"""Meeting Brief API: the wizard's backend. Every brief comes from the Copilot Studio agent.

Run:  .venv\\Scripts\\python -m uvicorn app.main:app --reload --port 8000
Docs: http://localhost:8000/docs
"""
import logging
import time

from fastapi import Depends, FastAPI, HTTPException, status
from fastapi.concurrency import run_in_threadpool
from fastapi.middleware.cors import CORSMiddleware

from . import copilot_agent
from .auth import copilot_token_for, current_user
from .config import get_settings
from .data import find_meeting, load_clients
from .models import BriefRequest, BriefResponse, ClientsResponse, ConsentRequest, User

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("meeting-brief")

settings = get_settings()
app = FastAPI(title="Meeting Brief API", version="0.2.0")
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_methods=["GET", "POST"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/api/health")
def health():
    """Server check (no sign-in, no data)."""
    return {"status": "ok", "agent": settings.agent_schema_name, "demoToday": settings.today}


@app.get("/api/connection-check")
async def connection_check(user: User = Depends(current_user)):
    """Free check: signs the user in to Copilot Studio (On-Behalf-Of) without calling the agent."""
    await run_in_threadpool(copilot_token_for, user)
    return {"signedInAs": user.email, "copilotStudioAccess": True}


@app.get("/api/clients", response_model=ClientsResponse)
async def clients(user: User = Depends(current_user)):
    """Client and meeting dropdowns, read live from SharePoint (no agent call, no credits)."""
    return await load_clients(user)


@app.post("/api/brief", response_model=BriefResponse)
async def brief(req: BriefRequest, user: User = Depends(current_user)):
    client, meeting = await find_meeting(user, req.accountId, req.meetingId)
    if not client:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Unknown client {req.accountId}.")
    if not meeting:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, f"Meeting {req.meetingId} does not belong to {client.name}.")

    started = time.perf_counter()
    token = await run_in_threadpool(copilot_token_for, user)
    reply = await copilot_agent.generate(req, token)
    elapsed = int((time.perf_counter() - started) * 1000)

    log.info("brief user=%s account=%s meeting=%s consent=%s ms=%d",
             user.email, req.accountId, req.meetingId, reply.consent, elapsed)
    return _response(reply, elapsed)


@app.post("/api/brief/consent", response_model=BriefResponse)
async def brief_consent(req: ConsentRequest, user: User = Depends(current_user)):
    """The user answered Copilot Studio's one-time "Connect to continue" card; the agent continues the brief."""
    started = time.perf_counter()
    token = await run_in_threadpool(copilot_token_for, user)
    reply = await copilot_agent.continue_after_consent(req.conversationId, req.data, token)
    elapsed = int((time.perf_counter() - started) * 1000)

    log.info("brief consent user=%s action=%s consent_again=%s ms=%d",
             user.email, req.data.get("action"), reply.consent, elapsed)
    return _response(reply, elapsed)


def _response(reply: copilot_agent.AgentReply, elapsed: int) -> BriefResponse:
    return BriefResponse(card=reply.card, elapsedMs=elapsed, conversationId=reply.conversation_id,
                         warnings=reply.warnings, consentRequired=reply.consent)

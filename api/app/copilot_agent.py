"""Sends one MeetingBriefRequest event to the Copilot Studio agent through the
Microsoft 365 Agents SDK for Python, and returns the agent's Adaptive Card brief.

The first time a user runs the agent, Copilot Studio may answer with a one-time
"Connect to continue" card (consent to use the user's own SharePoint connection).
That card is passed to the web app; when the user clicks Allow, `continue_after_consent`
sends the answer back in the same conversation and the agent goes on to build the brief.
"""
import asyncio
import json
import logging
from pathlib import Path

from fastapi import HTTPException, status
from microsoft_agents.activity import Activity
from microsoft_agents.copilotstudio.client import ConnectionSettings, CopilotClient

from .card import text_to_card
from .config import get_settings
from .models import BriefRequest

log = logging.getLogger(__name__)
ADAPTIVE_CARD = "application/vnd.microsoft.card.adaptive"
EVENT_NAME = "MeetingBriefRequest"
BRIEF_MARKER = "CLIENT MEETING BRIEF"        # first line of the agent's brief card (Build brief topic)
CONSENT_ACTIVITY = "connectors/consentCard"  # Copilot Studio's "Connect to continue" message
LAST_REPLY_FILE = Path(__file__).resolve().parent.parent / "logs" / "last-agent-reply.json"


class AgentReply:
    """What the agent answered: a brief card, a consent card, or a problem."""
    def __init__(self, card: dict, conversation_id: str, warnings: list[str] | None = None, consent: bool = False):
        self.card, self.conversation_id, self.warnings, self.consent = card, conversation_id, warnings or [], consent


def _client(token: str) -> CopilotClient:
    s = get_settings()
    settings = ConnectionSettings(
        environment_id=s.environment_id,
        agent_identifier=s.agent_schema_name,
        direct_connect_url=s.direct_connect_url or None,
    )
    return CopilotClient(settings, token)


def event_activity(req: BriefRequest, demo_today: str) -> Activity:
    """The event contract (agent/event-contract.json)."""
    return Activity(
        type="event",
        name=EVENT_NAME,
        value={**req.model_dump(), "demoToday": demo_today},
    )


def consent_activity(data: dict) -> Activity:
    """The user's click on the consent card, sent back like a card button press (Action.Submit)."""
    return Activity(type="message", value=data, channel_data={"postBack": True})


def _save_last_reply(reply: dict) -> None:
    """Keep the agent's last unexpected reply for troubleshooting (local file, no tokens)."""
    try:
        LAST_REPLY_FILE.parent.mkdir(exist_ok=True)
        LAST_REPLY_FILE.write_text(json.dumps(reply, indent=2, default=str), encoding="utf-8")
    except OSError:
        log.exception("could not save the agent reply")


def is_brief(card: dict) -> bool:
    return BRIEF_MARKER in json.dumps(card.get("body", []))


def _attachment_card(att) -> dict | None:
    if att.content_type != ADAPTIVE_CARD:
        return None
    content = att.content
    if isinstance(content, str):
        try:
            content = json.loads(content)
        except ValueError:
            return None
    return content if isinstance(content, dict) else None


def consent_actions(card: dict) -> list[dict]:
    """The Action.Submit data objects (Allow / Cancel) found anywhere in a consent card."""
    found: list[dict] = []

    def walk(x):
        if isinstance(x, dict):
            if x.get("type") == "Action.Submit" and isinstance(x.get("data"), dict):
                found.append(x["data"])
            for v in x.values():
                walk(v)
        elif isinstance(x, list):
            for v in x:
                walk(v)
    walk(card)
    return found


async def _send(client: CopilotClient, conversation_id: str, activity: Activity) -> AgentReply:
    """Send one activity and turn the agent's replies into an AgentReply."""
    cards, texts, raw, consent_card = [], [], [], None
    async for act in client.execute(conversation_id, activity):
        raw.append({
            "type": act.type, "name": getattr(act, "name", None), "text": act.text,
            "attachments": [{"contentType": a.content_type, "content": a.content} for a in (act.attachments or [])],
        })
        if act.type != "message":
            continue
        for att in act.attachments or []:
            card = _attachment_card(att)
            if not card:
                continue
            if getattr(act, "name", None) == CONSENT_ACTIVITY:
                consent_card = card
            else:
                cards.append(card)
        if act.text:
            texts.append(act.text)

    briefs = [c for c in cards if is_brief(c)]
    if briefs:
        return AgentReply(briefs[-1], conversation_id)

    if consent_card:
        return AgentReply(consent_card, conversation_id, consent=True)

    _save_last_reply({"conversationId": conversation_id, "activities": raw})
    error_text = next((t for t in texts if "error" in t.lower()), None)
    if error_text:
        log.warning("agent error reply: %s", error_text)
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"The agent reported an error: {error_text}"[:800])
    if cards:
        log.warning("agent returned a non-brief card: %s", json.dumps(cards[-1])[:2000])
        raise HTTPException(status.HTTP_409_CONFLICT, "The agent returned an unexpected card instead of the brief.")
    if texts:
        return AgentReply(text_to_card("\n\n".join(texts)), conversation_id,
                          ["The agent replied with text instead of an Adaptive Card; shown as plain text."])
    raise HTTPException(
        status.HTTP_502_BAD_GATEWAY,
        "The agent returned no brief. Check that the agent is published and the 'Prepare meeting brief' topic is on.",
    )


async def _start(client: CopilotClient) -> str:
    """Start a conversation without a greeting (no extra credits)."""
    conversation_id = ""
    async for act in client.start_conversation(emit_start_conversation_event=False):
        if act.conversation and act.conversation.id:
            conversation_id = act.conversation.id
    conversation_id = conversation_id or getattr(client, "_current_conversation_id", "") or ""
    if not conversation_id:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, "The agent did not start a conversation.")
    return conversation_id


async def _guard(coro) -> AgentReply:
    try:
        return await asyncio.wait_for(coro, timeout=get_settings().agent_timeout_seconds)
    except asyncio.TimeoutError:
        raise HTTPException(status.HTTP_504_GATEWAY_TIMEOUT, "The agent took too long to reply. Please try again.")
    except HTTPException:
        raise
    except Exception as exc:  # network / SDK errors
        log.exception("Copilot Studio call failed")
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Could not reach the agent: {exc.__class__.__name__}: {exc}"[:500])


async def generate(req: BriefRequest, token: str) -> AgentReply:
    async def run():
        client = _client(token)
        conversation_id = await _start(client)
        return await _send(client, conversation_id, event_activity(req, get_settings().today))
    return await _guard(run())


async def continue_after_consent(conversation_id: str, data: dict, token: str) -> AgentReply:
    """Send the user's Allow/Cancel back to the same conversation; the agent then continues the brief."""
    if data.get("action") == "Cancel":
        raise HTTPException(
            status.HTTP_403_FORBIDDEN,
            "You chose Cancel, so the agent cannot read SharePoint for you. Generate the brief again and choose Allow.",
        )

    async def run():
        return await _send(_client(token), conversation_id, consent_activity(data))
    return await _guard(run())

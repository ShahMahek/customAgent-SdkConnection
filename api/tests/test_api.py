"""API tests. The Copilot Studio agent and the Entra token exchange are replaced by fakes
inside the tests only, so no Microsoft service is called and no credits are used.

Run: .venv\\Scripts\\python -m pytest -q
"""
import base64
import json
import os
from types import SimpleNamespace

TENANT = "00000000-0000-0000-0000-000000000001"
os.environ.update(  # tests never read the real api/.env values
    TENANT_ID=TENANT, API_CLIENT_ID="test-client", API_CLIENT_SECRET="test-secret",
    ENVIRONMENT_ID="test-env", AGENT_SCHEMA_NAME="test_agent", DIRECT_CONNECT_URL="",
)

import pytest
from fastapi.testclient import TestClient

import asyncio

import httpx

from app import copilot_agent, data, main
from app.config import Settings
from app.copilot_agent import event_activity, is_brief
from app.models import BriefRequest

ALL = {"accountSnapshot": True, "dealsAndDiscounts": True, "openCases": True, "materialsToBring": True, "scorecard": False, "backorders": False}
BRIEF_CARD = {
    "type": "AdaptiveCard", "version": "1.5",
    "body": [{"type": "TextBlock", "text": "CLIENT MEETING BRIEF"}, {"type": "TextBlock", "text": "Line review - Silverline Marketplace HOL26 Layering Program"}],
}


def jwt(claims: dict) -> str:
    enc = lambda d: base64.urlsafe_b64encode(json.dumps(d).encode()).decode().rstrip("=")
    return f"{enc({'alg': 'none'})}.{enc(claims)}.sig"


AUTH = {"Authorization": "Bearer " + jwt({"tid": TENANT, "name": "Chloe Bennett", "preferred_username": "chloe@example.com"})}


def message(text=None, cards=(), name=None):
    atts = [SimpleNamespace(content_type=copilot_agent.ADAPTIVE_CARD, content=c) for c in cards]
    return SimpleNamespace(type="message", name=name, text=text, attachments=atts, conversation=None)


ALLOW = {"action": "Allow", "actionSubmitId": "Allow", "id": "submit", "_mcsConsentCardId": "card-1",
         "_mcsConsentConnectorId": "/providers/Microsoft.PowerApps/apis/shared_sharepointonline"}
CONSENT_CARD = {"type": "AdaptiveCard", "version": "1.3", "body": [
    {"type": "TextBlock", "text": "Connect to continue"},
    {"type": "ActionSet", "actions": [
        {"type": "Action.Submit", "title": "Allow", "data": ALLOW},
        {"type": "Action.Submit", "title": "Cancel", "data": {**ALLOW, "action": "Cancel", "actionSubmitId": "Cancel"}},
    ]},
]}


class FakeClient:
    """Stands in for the Agents SDK CopilotClient."""
    def __init__(self, replies):
        self.replies, self.sent = replies, []

    async def start_conversation(self, emit_start_conversation_event=True):
        assert emit_start_conversation_event is False  # no greeting = no extra credits
        yield SimpleNamespace(type="event", conversation=SimpleNamespace(id="conv-1"), attachments=None, text=None)

    async def execute(self, conversation_id, activity):
        self.sent.append(activity)
        for r in self.replies:
            yield r


@pytest.fixture
def agent(monkeypatch, tmp_path):
    """Returns a function that sets what the fake agent replies, and the fake client."""
    monkeypatch.setattr(main, "copilot_token_for", lambda user: "pp-token")
    monkeypatch.setattr(copilot_agent, "LAST_REPLY_FILE", tmp_path / "last-agent-reply.json")  # never touch the real log
    holder = {}

    def set_replies(*replies):
        holder["client"] = FakeClient(list(replies))
        monkeypatch.setattr(copilot_agent, "_client", lambda token: holder["client"])
        return holder["client"]
    return set_replies


REAL_ROWS = data._rows  # kept before the fixture below replaces it
FAKE_LISTS = {  # rows as data._rows returns them: {column display name: text}
    "Atlas_Meetings": [
        {"MeetingId": "LO-CAL2", "Subject": "Line review - Silverline Marketplace HOL26 Layering Program", "Start": "2026-10-20T14:00:00",
         "TimeZone": "America/New_York", "StartDisplay": "20 Oct 2026, 14:00–15:00 (America/New_York)", "IsPast": "No",
         "OpportunityExternalId": "SF-OPP-0904", "AccountExternalId": "SF-ACC-0120"},
        {"MeetingId": "CAL1", "Subject": "MegaMart review", "Start": "2026-09-10T10:00:00", "TimeZone": "UTC",
         "StartDisplay": "10 Sep 2026", "IsPast": "Yes", "OpportunityExternalId": "", "AccountExternalId": "SF-ACC-0001"},
        {"MeetingId": "ZZ-CAL9", "Subject": "No client", "Start": "2026-10-30T10:00:00", "AccountExternalId": ""},
    ],
    "Atlas_Accounts": [
        {"AccountExternalId": "SF-ACC-0120", "Name": "Silverline Marketplace", "Tier": "C", "Channel": "Off-Price", "OwnerName": "Chloe Bennett"},
        {"AccountExternalId": "SF-ACC-0001", "Name": "MegaMart", "Tier": "A", "Channel": "Mass", "OwnerName": "Chloe Bennett"},
        {"AccountExternalId": "SF-ACC-0021", "Name": "Silverline Retail", "Tier": "B", "Channel": "Online", "OwnerName": "Chloe Bennett"},
    ],
}


@pytest.fixture(autouse=True)
def fake_sharepoint(monkeypatch):
    """The dropdowns read SharePoint through Graph; replaced here so tests stay offline."""
    data._cache.clear()
    monkeypatch.setattr(data, "graph_token_for", lambda user: "graph-token")

    async def site_id(http):
        return "site-1"

    async def rows(http, site, name):
        return FAKE_LISTS[name]
    monkeypatch.setattr(data, "_site_id", site_id)
    monkeypatch.setattr(data, "_rows", rows)


client = TestClient(main.app)


def post_brief(account="SF-ACC-0120", meeting="LO-CAL2", options=ALL, headers=AUTH):
    return client.post("/api/brief", json={"accountId": account, "meetingId": meeting, "options": options}, headers=headers)


def test_health_names_the_agent():
    body = client.get("/api/health").json()
    assert body["status"] == "ok" and body["agent"] == "test_agent"


def test_sign_in_required():
    assert client.get("/api/clients").status_code == 401
    assert post_brief(headers={}).status_code == 401


def test_token_from_other_tenant_is_refused():
    other = {"Authorization": "Bearer " + jwt({"tid": "someone-else"})}
    assert client.get("/api/clients", headers=other).status_code == 401


def test_past_or_upcoming_is_worked_out_from_the_date():
    assert data.is_past("2026-09-10T10:00:00", "2026-10-07") is True
    assert data.is_past("2026-10-07T09:00:00", "2026-10-07") is False   # a meeting today is still upcoming
    assert data.is_past("2026-10-20T14:00:00", "2026-10-07") is False
    assert data.is_past("", "2026-10-07") is False


def test_past_label_ignores_the_stored_is_past_column(monkeypatch):
    """If the IsPast column is out of date, the label still follows the meeting date and 'today'."""
    rows = {**FAKE_LISTS, "Atlas_Meetings": [{**m, "IsPast": "Yes" if m.get("IsPast") == "No" else "No"} for m in FAKE_LISTS["Atlas_Meetings"]]}

    async def stale(http, site, name):
        return rows[name]
    monkeypatch.setattr(data, "_rows", stale)
    clients = {c["name"]: c for c in client.get("/api/clients", headers=AUTH).json()["clients"]}
    assert clients["Silverline Marketplace"]["meetings"][0]["isPast"] is False   # 20 Oct, after 7 Oct
    assert clients["MegaMart"]["meetings"][0]["isPast"] is True                  # 10 Sep, before 7 Oct


def test_empty_demo_today_uses_the_real_date():
    from datetime import date
    s = Settings(_env_file=None, demo_today="", tenant_id="t", api_client_id="c", api_client_secret="x",
                 environment_id="e", agent_schema_name="a")
    assert s.today == date.today().isoformat()


def test_dropdowns_come_from_sharepoint_lists():
    body = client.get("/api/clients", headers=AUTH).json()
    assert body["demoToday"] == "2026-10-07"
    clients = body["clients"]
    assert [c["name"] for c in clients] == ["MegaMart", "Silverline Marketplace"]  # only clients with meetings, by name
    silver = clients[1]
    assert silver["tier"] == "C" and silver["owner"] == "Chloe Bennett"
    m = silver["meetings"][0]
    assert m["meetingId"] == "LO-CAL2" and m["isPast"] is False and m["opportunityId"] == "SF-OPP-0904"
    assert m["display"] == "20 Oct 2026, 14:00–15:00 (America/New_York)"
    assert clients[0]["meetings"][0]["isPast"] is True and clients[0]["meetings"][0]["opportunityId"] is None


def test_graph_rows_use_column_display_names():
    """CSV-imported lists have internal names field_N; our columns must win over built-in ones."""
    def handler(request: httpx.Request):
        if request.url.path.endswith("/columns"):
            return httpx.Response(200, json={"value": [
                {"name": "field_1", "displayName": "MeetingId"}, {"name": "field_2", "displayName": "Name"},
                {"name": "FileLeafRef", "displayName": "Name"},
            ]})
        return httpx.Response(200, json={"value": [{"fields": {"field_1": "LO-CAL2", "field_2": "ours", "FileLeafRef": "builtin", "Score": 12.0}}]})

    async def run():
        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as http:
            return await REAL_ROWS(http, "site-1", "Atlas_Meetings")
    rows = asyncio.run(run())
    assert rows == [{"MeetingId": "LO-CAL2", "Name": "ours", "Score": "12.0"}]


def test_remembered_list_still_requires_a_valid_pass(monkeypatch):
    assert client.get("/api/clients", headers=AUTH).status_code == 200   # list now remembered for 60 s

    def expired(user):
        raise main.HTTPException(401, "Please sign in again (invalid_grant).")
    monkeypatch.setattr(data, "graph_token_for", expired)
    assert client.get("/api/clients", headers=AUTH).status_code == 401   # memory is not used without a valid pass


def test_sharepoint_access_denied_is_clear(monkeypatch):
    async def denied(http, site, name):
        raise main.HTTPException(403, "You do not have access to the Atlas SharePoint site or lists.")
    monkeypatch.setattr(data, "_rows", denied)
    r = client.get("/api/clients", headers=AUTH)
    assert r.status_code == 403 and "Atlas SharePoint" in r.json()["detail"]


def test_brief_comes_from_the_agent(agent):
    fake = agent(message(cards=[BRIEF_CARD]))
    r = post_brief()
    assert r.status_code == 200, r.text
    assert r.json()["card"] == BRIEF_CARD and r.json()["conversationId"] == "conv-1"
    sent = fake.sent[0]
    assert sent.type == "event" and sent.name == "MeetingBriefRequest"
    assert sent.value["accountId"] == "SF-ACC-0120" and sent.value["meetingId"] == "LO-CAL2"
    assert sent.value["options"] == ALL and sent.value["demoToday"] == "2026-10-07"


def test_card_sent_as_json_text_is_accepted(agent):
    agent(message(cards=[json.dumps(BRIEF_CARD)]))
    assert post_brief().json()["card"] == BRIEF_CARD


def test_agent_error_text_is_shown(agent):
    agent(message(text="Error Message: The connector 'SharePoint' returned an HTTP error with code 400."))
    r = post_brief()
    assert r.status_code == 502 and "connector 'SharePoint'" in r.json()["detail"]


def test_non_brief_card_is_reported(agent):
    agent(message(cards=[{"type": "AdaptiveCard", "body": [{"type": "TextBlock", "text": "Something else"}]}]))
    assert post_brief().status_code == 409


def test_consent_card_is_passed_to_the_web_app(agent):
    agent(message(cards=[CONSENT_CARD], name="connectors/consentCard"))
    body = post_brief().json()
    assert body["consentRequired"] is True and body["card"] == CONSENT_CARD and body["conversationId"] == "conv-1"
    assert copilot_agent.consent_actions(body["card"])[0]["action"] == "Allow"


def test_allow_continues_the_same_conversation_and_returns_the_brief(agent):
    fake = agent(message(cards=[BRIEF_CARD]))
    r = client.post("/api/brief/consent", json={"conversationId": "conv-1", "data": ALLOW}, headers=AUTH)
    assert r.status_code == 200, r.text
    assert r.json()["card"] == BRIEF_CARD and r.json()["consentRequired"] is False
    sent = fake.sent[0]
    assert sent.type == "message" and sent.value == ALLOW and sent.channel_data == {"postBack": True}


def test_cancel_consent_is_explained(agent):
    agent(message(cards=[BRIEF_CARD]))
    r = client.post("/api/brief/consent", json={"conversationId": "conv-1", "data": {**ALLOW, "action": "Cancel"}}, headers=AUTH)
    assert r.status_code == 403 and "Allow" in r.json()["detail"]


def test_consent_endpoint_only_accepts_consent_buttons(agent):
    agent(message(cards=[BRIEF_CARD]))
    for data in ({"action": "Allow"}, {"action": "Delete", "_mcsConsentCardId": "x"}):
        r = client.post("/api/brief/consent", json={"conversationId": "conv-1", "data": data}, headers=AUTH)
        assert r.status_code == 422
    r = client.post("/api/brief/consent", json={"conversationId": "bad id!", "data": ALLOW}, headers=AUTH)
    assert r.status_code == 422
    assert client.post("/api/brief/consent", json={"conversationId": "conv-1", "data": ALLOW}).status_code == 401

def test_plain_text_reply_is_wrapped_with_warning(agent):
    agent(message(text="Here is your brief."))
    body = post_brief().json()
    assert body["warnings"] and "Here is your brief." in json.dumps(body["card"])


def test_no_reply_is_an_error(agent):
    agent()
    assert post_brief().status_code == 502


def test_meeting_must_belong_to_client(agent):
    agent(message(cards=[BRIEF_CARD]))
    assert post_brief(account="SF-ACC-0021").status_code == 400  # Silverline Retail, not Silverline Marketplace


def test_rejects_bad_ids():
    assert post_brief(account="Silverline").status_code == 422


def test_is_brief():
    assert is_brief(BRIEF_CARD) and not is_brief({"body": []})


def test_event_contract():
    a = event_activity(BriefRequest(accountId="SF-ACC-0120", meetingId="LO-CAL2"), "2026-10-07")
    d = a.model_dump(mode="json", by_alias=True, exclude_unset=True)
    assert d["type"] == "event" and d["name"] == "MeetingBriefRequest"
    assert d["value"]["options"]["accountSnapshot"] is True and d["value"]["options"]["scorecard"] is False


def test_settings_are_required():
    with pytest.raises(ValueError):
        Settings(_env_file=None, tenant_id="", api_client_id="", api_client_secret="", environment_id="", agent_schema_name="")

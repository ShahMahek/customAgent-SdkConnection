# Client Meeting Brief wizard

Next.js + TypeScript wizard → Python FastAPI backend → Copilot Studio agent (Microsoft 365 Agents SDK for Python)
→ Atlas data in SharePoint. Part B, Approach 2 / Option A: a custom Standard agent behind our own UI.

```
web/   Next.js 15 + TypeScript   wizard screens, Microsoft sign-in (MSAL), Adaptive Card display   http://localhost:3000
api/   Python 3.12 + FastAPI     /api/clients, /api/brief, On-Behalf-Of token exchange, Agents SDK  http://localhost:8000/docs
agent/                           Copilot Studio setup: instructions, topic code (topic-build-brief.yaml, topic-test-brief.yaml), event contract
tests/                           expected briefs: SAL-01 and all 16 meetings (compare in the Copilot Studio test pane)
```

## Where things live (actyr tenant)

| What | Where |
|---|---|
| Copilot Studio agent | "Atlas Meeting Brief Assistant", schema `cr36c_AtlasMeetingBriefAssistant`, Default environment |
| SharePoint data | https://actyr.sharepoint.com/sites/AtlasSite – 7 `Atlas_*` lists + "Atlas Documents" library |
| Entra app registration | "Atlas Meeting Brief" – SPA redirect `http://localhost:3000`, scope `access_as_user`, Power Platform API `CopilotStudio.Copilots.Invoke`, Microsoft Graph `Sites.Read.All` (delegated, read-only), client secret (expires May 2027) |

Nothing is static: the client and meeting dropdowns are read live from `Atlas_Meetings` + `Atlas_Accounts`
(Microsoft Graph, as the signed-in user, no credits), and the brief comes from the agent.

## Run (two terminals, Command Prompt)

**1. API**
```cmd
cd C:\Mahek\CustomAgent\meeting-brief-wizard\api
.venv\Scripts\python -m uvicorn app.main:app --reload --port 8000
```

**2. Web**
```cmd
cd C:\Mahek\CustomAgent\meeting-brief-wizard\web
npm run dev
```
Open http://localhost:3000 and sign in with a work account from the actyr tenant.

First time on a new machine: `cd api && python -m venv .venv && .venv\Scripts\pip install -r requirements.txt`,
`cd web && npm install`, then copy `api\.env.example` → `api\.env` and `web\.env.local.example` → `web\.env.local`
and fill in the values (all are required).

## How a brief is made

1. The web app signs the user in and gets a token for **our API** (plus consent for Copilot Studio at first sign-in).
2. The API swaps it **On-Behalf-Of** the user for a Copilot Studio token.
3. The API sends one `MeetingBriefRequest` event (`agent/event-contract.json`) to the **published** agent with the Agents SDK.
4. The agent's "Prepare meeting brief" topic reads the IDs and options, "Build brief" reads the 7 SharePoint lists **as that user**
   and replies with one Adaptive Card, then ends the conversation.

`GET /api/connection-check` does steps 1–2 only (no agent call, no credits) – the wizard shows it as "Connected to Copilot Studio".

**First brief per user:** Copilot Studio answers with a one-time "Connect to continue" card (consent to use the user's own
SharePoint connection). `/api/brief` returns it with `consentRequired: true`; the wizard shows it, and when the user
clicks **Allow**, `POST /api/brief/consent` sends that answer into the same conversation and the agent returns the brief.
Microsoft remembers the consent, so later briefs come straight back. The app never clicks Allow for the user.

**Sign out** signs out of this app only (MSAL clears its stored passes; the Microsoft session in the browser stays),
so "Sign in with Microsoft" brings the user back without a password.

| Endpoint | Called when | Credits |
|---|---|---|
| `GET /api/health` | server check | – |
| `GET /api/connection-check` | page opens | free |
| `GET /api/clients` | Step 2 opens (live from SharePoint via Graph) | free |
| `POST /api/brief` | Generate brief | yes |
| `POST /api/brief/consent` | user clicks Allow (first time only) | part of that brief |

Unexpected agent replies are saved to `api/logs/last-agent-reply.json` (no tokens) for troubleshooting.

## Costs

Building and testing in the Copilot Studio test pane is free (Standard agent). Every brief requested from the wizard runs the
**published** agent and uses Copilot Credits. Type `test brief` in the test pane to test the brief for free (Silverline, SAL-01).

## Tests

```cmd
cd api && .venv\Scripts\python -m pytest -q
cd web && npm run typecheck && npm run lint && npm run build
```
The API tests replace the agent and the token exchange with fakes, so they never call Microsoft.

"""The wizard's client and meeting dropdowns, read live from SharePoint with Microsoft Graph.

Read as the signed-in user (On-Behalf-Of, Sites.Read.All read-only), so people only see
clients and meetings they are allowed to see. This does not call the agent: no Copilot Credits.

The lists were created from CSV files, so SharePoint gave the columns internal names like
field_1, field_2. Column display names (MeetingId, AccountExternalId, ...) are mapped to those
internal names by reading the list's columns, so nothing depends on the field_N numbering.
"""
import time
from urllib.parse import urlparse

import httpx
from fastapi import HTTPException, status
from fastapi.concurrency import run_in_threadpool

from .auth import graph_token_for
from .config import get_settings
from .models import Client, ClientsResponse, Meeting, User

GRAPH = "https://graph.microsoft.com/v1.0"
_cache: dict[str, tuple[float, ClientsResponse]] = {}   # per user, short-lived


async def _get(http: httpx.AsyncClient, url: str) -> dict:
    r = await http.get(url)
    if r.status_code in (401, 403):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "You do not have access to the Atlas SharePoint site or lists.")
    if r.status_code == 404:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"SharePoint item not found: {url.split('?')[0]}")
    if r.status_code >= 400:
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"SharePoint read failed ({r.status_code}).")
    return r.json()


async def _site_id(http: httpx.AsyncClient) -> str:
    u = urlparse(get_settings().sharepoint_site_url)
    return (await _get(http, f"{GRAPH}/sites/{u.netloc}:{u.path}?$select=id"))["id"]


async def _rows(http: httpx.AsyncClient, site_id: str, list_name: str) -> list[dict[str, str]]:
    """All items of a list as {display name: text value}."""
    base = f"{GRAPH}/sites/{site_id}/lists/{list_name}"
    cols = (await _get(http, f"{base}/columns?$select=name,displayName"))["value"]
    display = {c["name"]: c["displayName"] for c in cols}
    url, rows = f"{base}/items?$expand=fields&$top=999", []
    while url:
        page = await _get(http, url)
        for item in page["value"]:
            row: dict[str, str] = {}
            # Our CSV columns (field_N) win over SharePoint built-in columns with the same display name.
            for k, v in sorted(item.get("fields", {}).items(), key=lambda kv: kv[0].startswith("field_")):
                row[display.get(k, k)] = "" if v is None else str(v).strip()
            rows.append(row)
        url = page.get("@odata.nextLink")
    return rows


def is_past(start: str, today: str) -> bool:
    """A meeting is past when its date (from Start, e.g. 2026-10-20T14:00:00) is before today.
    Worked out on every load, so it stays right as days go by (the list's IsPast column is not used)."""
    day = start[:10]
    return bool(day) and day < today


async def load_clients(user: User) -> ClientsResponse:
    s = get_settings()
    # Swap the user's pass first, on every request: Microsoft rejects an expired or invalid pass here,
    # so the short-lived memory below is only ever used for a verified user. (MSAL reuses the swapped
    # pass while it is valid, so this is cheap.)
    token = await run_in_threadpool(graph_token_for, user)

    key = user.email or user.token or ""
    hit = _cache.get(key)
    if hit and time.monotonic() - hit[0] < s.dropdown_cache_seconds:
        return hit[1]

    async with httpx.AsyncClient(headers={"Authorization": f"Bearer {token}"}, timeout=30) as http:
        site_id = await _site_id(http)
        meetings = await _rows(http, site_id, s.meetings_list)
        accounts = {a.get("AccountExternalId"): a for a in await _rows(http, site_id, s.accounts_list)}

    today = s.today
    clients: dict[str, Client] = {}
    for m in sorted(meetings, key=lambda m: m.get("Start", "")):
        acc_id = m.get("AccountExternalId", "")
        a = accounts.get(acc_id)
        if not acc_id or not a:
            continue  # meeting without a client the user can see
        c = clients.setdefault(acc_id, Client(
            accountId=acc_id, name=a.get("Name", acc_id), tier=a.get("Tier", ""),
            channel=a.get("Channel", ""), owner=a.get("OwnerName", ""), meetings=[],
        ))
        c.meetings.append(Meeting(
            meetingId=m.get("MeetingId", ""), subject=m.get("Subject", ""), start=m.get("Start", ""),
            timeZone=m.get("TimeZone", ""), display=m.get("StartDisplay", ""), isPast=is_past(m.get("Start", ""), today),
            opportunityId=m.get("OpportunityExternalId") or None,
        ))

    result = ClientsResponse(demoToday=today, clients=sorted(clients.values(), key=lambda c: c.name))
    _cache[key] = (time.monotonic(), result)
    return result


async def find_meeting(user: User, account_id: str, meeting_id: str):
    """Return (client, meeting) from live SharePoint data; meeting is None if it does not belong to the client."""
    for c in (await load_clients(user)).clients:
        if c.accountId == account_id:
            return c, next((m for m in c.meetings if m.meetingId == meeting_id), None)
    return None, None

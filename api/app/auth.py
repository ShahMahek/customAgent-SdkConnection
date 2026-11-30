"""Who is calling, and getting a Copilot Studio token for them.

The web app signs the user in and sends `Authorization: Bearer <token for this API>`.
That token is exchanged with Microsoft Entra ID using the On-Behalf-Of flow for a
Power Platform token (CopilotStudio.Copilots.Invoke) for the SAME user, so the agent
reads SharePoint with that user's permissions. Entra validates the incoming token
(signature, audience, expiry) during the exchange; an invalid token is refused.
"""
import base64
import json
from functools import lru_cache

import msal
from fastapi import Header, HTTPException, status

from .config import get_settings
from .models import User

POWER_PLATFORM_SCOPE = "https://api.powerplatform.com/.default"
GRAPH_SCOPE = "https://graph.microsoft.com/.default"


def _claims(token: str) -> dict:
    """Read display claims from a JWT. Used only for showing the name; trust comes from the OBO exchange."""
    try:
        payload = token.split(".")[1]
        return json.loads(base64.urlsafe_b64decode(payload + "=" * (-len(payload) % 4)))
    except Exception:
        return {}


async def current_user(authorization: str | None = Header(default=None)) -> User:
    s = get_settings()
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in required.")
    token = authorization.split(" ", 1)[1].strip()
    c = _claims(token)
    if c.get("tid") and c["tid"] != s.tenant_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Token is from a different tenant.")
    return User(name=c.get("name", "Signed-in user"), email=c.get("preferred_username", c.get("upn", "")), token=token)


@lru_cache
def _msal_app() -> msal.ConfidentialClientApplication:
    s = get_settings()
    return msal.ConfidentialClientApplication(
        client_id=s.api_client_id,
        client_credential=s.api_client_secret,
        authority=f"https://login.microsoftonline.com/{s.tenant_id}",
    )


def _on_behalf_of(user: User, scope: str, what: str) -> str:
    """Swap the user's API token for a token for another Microsoft API, for the same user."""
    result = _msal_app().acquire_token_on_behalf_of(user_assertion=user.token, scopes=[scope])
    if "access_token" not in result:
        err = result.get("error", "unknown_error")
        detail = result.get("error_description", "").split("\r\n")[0]
        if err == "consent_required" or "AADSTS65001" in detail:
            raise HTTPException(
                status.HTTP_403_FORBIDDEN,
                f"Permission to {what} has not been accepted yet. Sign out, sign in again and accept the permissions.",
            )
        if err in ("invalid_grant", "interaction_required"):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, f"Please sign in again ({err}).")
        raise HTTPException(status.HTTP_502_BAD_GATEWAY, f"Token exchange failed: {err}. {detail}")
    return result["access_token"]


def copilot_token_for(user: User) -> str:
    """Copilot Studio token (CopilotStudio.Copilots.Invoke) for the signed-in user."""
    return _on_behalf_of(user, POWER_PLATFORM_SCOPE, "use Copilot Studio")


def graph_token_for(user: User) -> str:
    """Microsoft Graph token (Sites.Read.All, read-only) for the signed-in user."""
    return _on_behalf_of(
        user, GRAPH_SCOPE,
        "read the Atlas SharePoint lists (Sites.Read.All) – an admin must approve it once in Entra (API permissions > Grant admin consent)",
    )

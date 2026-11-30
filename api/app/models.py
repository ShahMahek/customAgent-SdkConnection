"""Request and response shapes shared by the API and the web app."""
from typing import Any, Literal

from pydantic import BaseModel, Field, field_validator


class BriefOptions(BaseModel):
    accountSnapshot: bool = True
    dealsAndDiscounts: bool = True
    openCases: bool = True
    materialsToBring: bool = True
    scorecard: bool = False
    backorders: bool = False


class BriefRequest(BaseModel):
    task: Literal["client_meeting_brief"] = "client_meeting_brief"
    accountId: str = Field(pattern=r"^SF-ACC-\d{4}$")
    meetingId: str = Field(pattern=r"^(?:[A-Z]{2}-)?CAL\d+$")
    options: BriefOptions = BriefOptions()


class BriefResponse(BaseModel):
    card: dict[str, Any]                       # Adaptive Card JSON from the Copilot Studio agent
    elapsedMs: int
    conversationId: str | None = None
    warnings: list[str] = []
    consentRequired: bool = False              # card is Copilot Studio's one-time "Connect to continue" card


class ConsentRequest(BaseModel):
    """The user's answer to the one-time "Connect to continue" card."""
    conversationId: str = Field(pattern=r"^[A-Za-z0-9._:-]{1,128}$")
    data: dict[str, Any]                       # the Action.Submit data of the button the user clicked

    @field_validator("data")
    @classmethod
    def _consent_button_only(cls, v: dict[str, Any]) -> dict[str, Any]:
        if v.get("action") not in ("Allow", "Cancel") or "_mcsConsentCardId" not in v or len(str(v)) > 4000:
            raise ValueError("Only the Allow or Cancel button of the consent card can be sent.")
        return v


class Meeting(BaseModel):
    meetingId: str
    subject: str
    start: str
    timeZone: str
    display: str
    isPast: bool
    opportunityId: str | None = None


class Client(BaseModel):
    accountId: str
    name: str
    tier: str
    channel: str
    owner: str
    meetings: list[Meeting]


class ClientsResponse(BaseModel):
    demoToday: str
    clients: list[Client]


class User(BaseModel):
    name: str
    email: str
    token: str | None = None   # the user's access token for this API

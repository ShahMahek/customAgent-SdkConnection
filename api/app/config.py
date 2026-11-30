"""App settings, read from environment variables or api/.env.

Every brief comes from the Copilot Studio agent, called
as the signed-in user, so all of these settings are required.
"""
from datetime import date
from functools import lru_cache
from pathlib import Path

from pydantic import model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

API_DIR = Path(__file__).resolve().parent.parent          # meeting-brief-wizard/api
PROJECT_DIR = API_DIR.parent                              # meeting-brief-wizard


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=API_DIR / ".env", env_file_encoding="utf-8", extra="ignore")

    # "Today" for deciding if a meeting is past or upcoming. Set for the Atlas demo data (2026-10-07);
    # leave empty to use the real date.
    demo_today: str = "2026-10-07"
    cors_origins: str = "http://localhost:3000"

    # Entra app registration (sign-in + On-Behalf-Of)
    tenant_id: str = ""
    api_client_id: str = ""
    api_client_secret: str = ""

    # Copilot Studio agent (Settings > Advanced > Metadata)
    environment_id: str = ""
    agent_schema_name: str = ""
    direct_connect_url: str = ""
    agent_timeout_seconds: float = 90

    # SharePoint site with the Atlas lists; the wizard's client/meeting dropdowns are read live from here
    sharepoint_site_url: str = "https://actyr.sharepoint.com/sites/AtlasSite"
    meetings_list: str = "Atlas_Meetings"
    accounts_list: str = "Atlas_Accounts"
    dropdown_cache_seconds: float = 60

    @model_validator(mode="after")
    def _check_required(self):
        required = ["tenant_id", "api_client_id", "api_client_secret"]
        if not self.direct_connect_url:
            required += ["environment_id", "agent_schema_name"]
        missing = [k.upper() for k in required if not getattr(self, k)]
        if missing:
            raise ValueError(f"Missing settings in api/.env: {', '.join(missing)}")
        return self

    @property
    def today(self) -> str:
        """ISO date used as 'today': DEMO_TODAY if set, otherwise the real date."""
        return self.demo_today.strip() or date.today().isoformat()

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()

import os
from pathlib import Path

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class AppConfig(BaseSettings):
    """How this copy of Lykke is run."""

    API_PREFIX: str = ""
    # The address you open Lykke at. Use https:// for anything beyond this machine.
    WEB_DOMAIN: str = "http://localhost:8888"
    DEBUG: bool = False
    # Where push services can reach you if your notifications cause trouble.
    VAPID_CONTACT_EMAIL: str = "owner@example.com"
    VAPID_SECRET_KEY: str = ""
    VAPID_PUBLIC_KEY: str = ""
    # How often to check Google for calendar changes.
    CALENDAR_SYNC_INTERVAL_MINUTES: int = Field(default=5, ge=1)
    ENVIRONMENT: str = "production"
    # Everything Lykke knows: lykke.db, settings.yaml and credentials.json.
    DATA_DIR: Path = Path("~/.lykke")
    ANTHROPIC_API_KEY: str = ""
    ANTHROPIC_MODEL: str = (
        "claude-sonnet-4-6"  # Default Sonnet; override via ANTHROPIC_MODEL env
    )
    ANTHROPIC_FALLBACK_MODEL: str = (
        "claude-sonnet-4-6"  # Used when configured model returns 404
    )
    OPENAI_API_KEY: str = ""
    OPENAI_MODEL: str = "gpt-4o-mini"  # Default to cheaper model
    SMART_NOTIFICATIONS_ENABLED: bool = True  # Feature flag
    SMART_NOTIFICATION_RATE_LIMIT_MINUTES: int = 10  # Prevent spam
    SENTRY_DSN: str = ""
    BRAIN_DUMP_ENCRYPTION_KEY: str = ""

    @property
    def data_dir(self) -> Path:
        """DATA_DIR as a full path."""
        return self.DATA_DIR.expanduser()

    @field_validator("VAPID_SECRET_KEY", "VAPID_PUBLIC_KEY", mode="before")
    @classmethod
    def fix_pem_newlines(cls, v: str) -> str:
        if v:
            return v.replace("\\n", "\n")
        return v

    model_config = SettingsConfigDict(
        env_file=os.getenv("ENV_FILE", ".env"),
        case_sensitive=True,
    )


app_config = AppConfig()
os.environ["ANTHROPIC_API_KEY"] = app_config.ANTHROPIC_API_KEY

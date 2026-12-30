import os
from pathlib import Path
from typing import Self

from cryptography.hazmat.primitives.serialization import (
    load_pem_private_key,
    load_pem_public_key,
)
from pydantic import Field, field_validator, model_validator
from pydantic_settings import (
    BaseSettings,
    PydanticBaseSettingsSource,
    SettingsConfigDict,
)
from webpush.vapid import VAPID  # type: ignore

from lykke.core.keys_file import KeysFileSource


class AppConfig(BaseSettings):
    """How this copy of Lykke is run. It's the same from start to stop.

    What people choose in the app isn't here, because that changes while Lykke runs.
    """

    API_PREFIX: str = ""
    # The address you open Lykke at. Use https:// for anything beyond this machine.
    WEB_DOMAIN: str = "http://localhost:8888"
    DEBUG: bool = False
    # Where push services can reach you if your notifications cause trouble.
    VAPID_CONTACT_EMAIL: str = "owner@example.com"
    # What notifications are signed with, as PEM. From .env, or else from keys.json.
    VAPID_SECRET_KEY: str = Field(repr=False)
    VAPID_PUBLIC_KEY: str = Field(repr=False)
    # How often to check Google for calendar changes.
    CALENDAR_SYNC_INTERVAL_MINUTES: int = Field(default=5, ge=1)
    ENVIRONMENT: str = "production"
    # Everything Lykke knows: lykke.db, settings.yaml, credentials.json
    # and keys.json.
    DATA_DIR: Path = Path("~/.lykke")
    ANTHROPIC_API_KEY: str = Field(default="", repr=False)
    ANTHROPIC_MODEL: str = (
        "claude-sonnet-4-6"  # Default Sonnet; override via ANTHROPIC_MODEL env
    )
    ANTHROPIC_FALLBACK_MODEL: str = (
        "claude-sonnet-4-6"  # Used when configured model returns 404
    )
    OPENAI_API_KEY: str = Field(default="", repr=False)
    OPENAI_MODEL: str = "gpt-4o-mini"  # Default to cheaper model
    SMART_NOTIFICATIONS_ENABLED: bool = True  # Feature flag
    SMART_NOTIFICATION_RATE_LIMIT_MINUTES: int = 10  # Prevent spam
    SENTRY_DSN: str = ""
    # What brain dumps are encrypted with. From .env, or else from keys.json.
    BRAIN_DUMP_ENCRYPTION_KEY: str = Field(repr=False)

    @property
    def data_dir(self) -> Path:
        """DATA_DIR as a full path."""
        return self.DATA_DIR.expanduser()

    @property
    def application_server_key(self) -> str:
        """VAPID_PUBLIC_KEY, the way browsers want it."""
        public_key = load_pem_public_key(self.VAPID_PUBLIC_KEY.encode())
        return str(VAPID.get_application_server_key(public_key))

    @field_validator("VAPID_SECRET_KEY", "VAPID_PUBLIC_KEY", mode="before")
    @classmethod
    def fix_pem_newlines(cls, v: str) -> str:
        if v:
            return v.replace("\\n", "\n")
        return v

    @model_validator(mode="after")
    def check_push_keys(self) -> Self:
        """With keys that don't belong together, no notification would arrive."""
        try:
            secret_key = load_pem_private_key(self.VAPID_SECRET_KEY.encode(), None)
            public_key = load_pem_public_key(self.VAPID_PUBLIC_KEY.encode())
        except ValueError as error:
            raise ValueError(
                "VAPID_SECRET_KEY and VAPID_PUBLIC_KEY should be keys in PEM format"
            ) from error
        if secret_key.public_key() != public_key:
            raise ValueError(
                "VAPID_SECRET_KEY and VAPID_PUBLIC_KEY don't belong together. "
                "Set both of them, or neither"
            )
        return self

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        """Say where values come from. The first one that has a value wins."""
        _ = file_secret_settings
        return (
            init_settings,
            env_settings,
            dotenv_settings,
            KeysFileSource(settings_cls),
        )

    model_config = SettingsConfigDict(
        env_file=os.getenv("ENV_FILE", ".env"),
        case_sensitive=True,
        frozen=True,
        env_ignore_empty=True,  # KEY= counts as not set
        hide_input_in_errors=True,  # or a mistake would print the keys
    )


# The keys are required, and it's the sources that give them.
app_config = AppConfig()  # type: ignore[call-arg]

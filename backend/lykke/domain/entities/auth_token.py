from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from lykke.domain.entities.base import BaseEntityObject
from lykke.domain.events.base import EntityUpdatedEvent
from lykke.domain.value_objects.update import AuthTokenUpdateObject


@dataclass(kw_only=True)
class AuthTokenEntity(BaseEntityObject):
    user_id: UUID
    platform: str
    token: str
    refresh_token: str | None = None
    token_uri: str | None = None
    client_id: str | None = None
    client_secret: str | None = None
    scopes: list[Any] | None = None
    expires_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def renew(self, granted: AuthTokenEntity) -> AuthTokenEntity:
        """Take over what a newer sign-in to the same account was granted."""
        renewed = granted.clone(id=self.id, created_at=self.created_at)
        # Events are sent to apps, so this one doesn't say what the new secrets are.
        renewed.add_event(
            EntityUpdatedEvent(
                user_id=self.user_id, update_object=AuthTokenUpdateObject()
            )
        )
        return renewed

    def google_credentials(self) -> Any:
        """Build Google credentials from token fields."""
        from google.oauth2.credentials import Credentials

        return Credentials(
            token=self.token,
            refresh_token=self.refresh_token,
            token_uri=self.token_uri,
            client_id=self.client_id,
            client_secret=self.client_secret,
            scopes=self.scopes,
            # Lets the library refresh first instead of after a rejected request. It wants
            # UTC without a timezone.
            expiry=self.expires_at and self.expires_at.replace(tzinfo=None),
        )

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING

from lykke.core.exceptions import DomainError
from lykke.domain.events.device_session_events import (
    DeviceSessionRenamedEvent,
    DeviceSessionSeenEvent,
)
from lykke.domain.value_objects.update import DeviceSessionUpdateObject

from .base import BaseEntityObject

if TYPE_CHECKING:
    from lykke.domain.events.base import EntityUpdatedEvent

IDLE_LIFETIME = timedelta(days=90)
# Saving every request would be a lot of writing for a date nobody reads that closely.
_SEEN_PRECISION = timedelta(hours=1)


@dataclass(kw_only=True)
class DeviceSessionEntity(
    BaseEntityObject[
        DeviceSessionUpdateObject, "EntityUpdatedEvent[DeviceSessionUpdateObject]"
    ]
):
    """A device that was signed in with a code. Holds a hash of its token, never the token."""

    token_hash: str = field(repr=False)
    name: str
    created_at: datetime = field(default_factory=lambda: datetime.now(UTC))
    last_seen_at: datetime = field(default_factory=lambda: datetime.now(UTC))

    def is_expired(self, now: datetime) -> bool:
        """Whether the device has gone unused for so long that it has to sign in again."""
        return now - self.last_seen_at >= IDLE_LIFETIME

    def needs_seen_update(self, now: datetime) -> bool:
        """Whether last_seen_at is old enough to be worth saving again."""
        return now - self.last_seen_at > _SEEN_PRECISION

    def mark_seen(self, now: datetime) -> DeviceSessionEntity:
        """Remember that the device was used just now."""
        return self.apply_update(
            DeviceSessionUpdateObject(last_seen_at=now), DeviceSessionSeenEvent
        )

    def rename(self, name: str) -> DeviceSessionEntity:
        """Call the device something that its owner recognises."""
        name = name.strip()
        if not name:
            raise DomainError("A device needs a name")
        return self.apply_update(
            DeviceSessionUpdateObject(name=name), DeviceSessionRenamedEvent
        )

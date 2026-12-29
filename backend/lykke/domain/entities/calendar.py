from __future__ import annotations

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import TYPE_CHECKING
from uuid import UUID

from lykke.domain.events.calendar_events import CalendarSyncedEvent
from lykke.domain.value_objects.update import CalendarUpdateObject

from .base import BaseEntityObject

if TYPE_CHECKING:
    from lykke.domain.events.calendar_events import CalendarUpdatedEvent
    from lykke.domain.value_objects.sync import CalendarSyncError
    from lykke.domain.value_objects.task import EventCategory

MAX_SYNC_BACKOFF = timedelta(hours=1)
# Syncs are started by a clock that ticks every minute. Being due slightly early keeps a
# 5 minute interval from slipping to 6.
_TICK_SLACK = timedelta(seconds=15)


@dataclass(kw_only=True)
class CalendarEntity(BaseEntityObject[CalendarUpdateObject, "CalendarUpdatedEvent"]):
    user_id: UUID
    name: str
    auth_token_id: UUID | None = None
    platform_id: str
    platform: str
    default_event_category: EventCategory | None = None
    sync_enabled: bool = False
    # Where the provider should continue from. None means read everything.
    sync_token: str | None = None
    last_sync_at: datetime | None = None
    last_full_sync_at: datetime | None = None
    next_sync_at: datetime | None = None
    sync_error: CalendarSyncError | None = None
    sync_failures: int = 0
    id: UUID = field(default=None, init=True)  # type: ignore[assignment]

    def __post_init__(self) -> None:
        # Generate UUID5 based on platform and platform_id for deterministic IDs
        # Only generates if id was not explicitly provided
        # Check if id needs to be generated (mypy doesn't understand field override)
        current_id = object.__getattribute__(self, "id")
        if current_id is None:
            namespace = uuid.uuid5(uuid.NAMESPACE_DNS, "lykke.day")
            name = f"{self.platform}:{self.platform_id}"
            generated_id = uuid.uuid5(namespace, name)
            object.__setattr__(self, "id", generated_id)
        # After this point, self.id is guaranteed to be a UUID

    @property
    def can_sync(self) -> bool:
        """Whether this calendar comes from a provider and is switched on."""
        return (
            self.sync_enabled
            and self.platform != "lykke"
            and self.auth_token_id is not None
        )

    @property
    def is_syncing_fine(self) -> bool:
        """Whether this calendar is in use and its last sync worked."""
        return self.can_sync and self.sync_error is None

    def connect(self, auth_token_id: UUID) -> CalendarEntity:
        """Use this sign-in from now on, starting with a sync right away."""
        return self._with_sync_state(
            auth_token_id=auth_token_id,
            next_sync_at=None,
            sync_error=None,
            sync_failures=0,
        )

    def disconnect(self) -> CalendarEntity:
        """Stop syncing and let go of the sign-in. Events stay."""
        return self._with_sync_state(
            auth_token_id=None,
            sync_enabled=False,
            sync_error=None,
            sync_failures=0,
        )

    def is_sync_due(self, now: datetime, max_age: timedelta | None = None) -> bool:
        """Whether it's time to sync, or the data is older than max_age.

        A failing calendar always waits for its scheduled retry.
        """
        if self.next_sync_at is None or self.next_sync_at <= now:
            return True
        if max_age is None or self.sync_failures:
            return False
        return self.last_sync_at is None or now - self.last_sync_at >= max_age

    def record_sync(
        self, *, now: datetime, interval: timedelta, sync_token: str | None, full: bool
    ) -> CalendarEntity:
        """Remember a sync that worked."""
        return self._with_sync_state(
            sync_token=sync_token,
            last_sync_at=now,
            last_full_sync_at=now if full else self.last_full_sync_at,
            next_sync_at=now + interval - _TICK_SLACK,
            sync_error=None,
            sync_failures=0,
        )

    def record_sync_failure(
        self, *, now: datetime, interval: timedelta, error: CalendarSyncError
    ) -> CalendarEntity:
        """Remember a sync that didn't work, waiting longer after each one in a row."""
        failures = self.sync_failures + 1
        longest = max(MAX_SYNC_BACKOFF, interval)
        # Past a few doublings the limit always wins; this keeps the number small.
        wait = min(interval * 2 ** min(failures, 10), longest)
        return self._with_sync_state(
            next_sync_at=now + wait - _TICK_SLACK,
            sync_error=error,
            sync_failures=failures,
        )

    def _with_sync_state(self, **state: object) -> CalendarEntity:
        updated = self.clone(**state)
        updated.add_event(
            CalendarSyncedEvent(
                user_id=self.user_id, update_object=CalendarUpdateObject()
            )
        )
        return updated

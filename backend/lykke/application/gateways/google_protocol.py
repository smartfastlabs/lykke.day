"""Protocol for Google Calendar gateway."""

from collections.abc import Collection
from dataclasses import dataclass
from datetime import datetime
from typing import Any, Protocol

from lykke.domain.entities import AuthTokenEntity, CalendarEntity

# An event as Google's API returns it:
# https://developers.google.com/workspace/calendar/api/v3/reference/events
type GoogleEvent = dict[str, Any]


@dataclass(frozen=True)
class GoogleCalendarInfo:
    """A calendar as listed by Google."""

    platform_id: str
    name: str
    is_primary: bool


@dataclass(frozen=True)
class GoogleCalendarChanges:
    """What Google says about a calendar, in its own format."""

    # Every occurrence of a repeating event is its own event. Includes cancelled ones.
    events: list[GoogleEvent]
    # Cancelled events, with one ID for a whole repeating event.
    cancelled_event_ids: set[str]
    next_sync_token: str | None


class GoogleCalendarGatewayProtocol(Protocol):
    """Protocol defining the interface for Google Calendar gateways."""

    async def load_changes(
        self,
        calendar: CalendarEntity,
        token: AuthTokenEntity,
        *,
        since: datetime,
        sync_token: str | None,
    ) -> GoogleCalendarChanges:
        """Load what changed since the sync token, or without one, everything since a time.

        Raises:
            SyncTokenExpiredError: If Google forgot the sync token.
            TokenExpiredError: If the owner has to sign in again.
        """
        ...

    async def load_events(
        self,
        calendar: CalendarEntity,
        token: AuthTokenEntity,
        event_ids: Collection[str],
    ) -> dict[str, GoogleEvent]:
        """Load events by ID. Those that no longer exist are left out.

        Raises:
            TokenExpiredError: If the owner has to sign in again.
        """
        ...

    async def list_calendars(self, token: AuthTokenEntity) -> list[GoogleCalendarInfo]:
        """List every calendar the account can see.

        Raises:
            GoogleApiDisabledError: If the owner's Google client can't read calendars.
            GoogleConnectionError: If anything else went wrong.
        """
        ...

    async def revoke(self, token: AuthTokenEntity) -> bool:
        """Ask Google to forget the sign-in. Returns whether it confirmed that."""
        ...

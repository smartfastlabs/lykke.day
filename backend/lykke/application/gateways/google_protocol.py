"""Protocol for Google Calendar gateway."""

from dataclasses import dataclass
from datetime import datetime
from typing import TYPE_CHECKING, Protocol

from lykke.domain.entities import (
    AuthTokenEntity,
    CalendarEntity,
    CalendarEntryEntity,
    CalendarEntrySeriesEntity,
)

if TYPE_CHECKING:
    from uuid import UUID


@dataclass(frozen=True)
class GoogleCalendarInfo:
    """A calendar as listed by Google."""

    platform_id: str
    name: str
    is_primary: bool


class GoogleCalendarGatewayProtocol(Protocol):
    """Protocol defining the interface for Google Calendar gateways."""

    async def load_calendar_events(
        self,
        calendar: CalendarEntity,
        lookback: datetime,
        token: AuthTokenEntity,
        *,
        user_timezone: str | None = None,
        sync_token: str | None = None,
    ) -> tuple[
        list[CalendarEntryEntity],
        list[CalendarEntryEntity],
        list[CalendarEntrySeriesEntity],
        list["UUID"],
        str | None,
    ]:
        """Load calendar entries and series from Google Calendar (full or incremental).

        Args:
            calendar: The calendar to load entries from.
            lookback: The datetime to look back from.
            token: The authentication token.
            sync_token: Optional sync token for incremental syncs. If provided,
                only changes since the token will be returned.

        Returns:
            Tuple of (
                new/updated entries,
                deleted entries,
                series,
                cancelled series IDs,
                next sync token,
            ).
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

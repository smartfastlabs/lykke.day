"""Protocol for Google Calendar gateway."""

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

    from google_auth_oauthlib.flow import Flow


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

    def get_flow(self, flow_name: str) -> "Flow":
        """Get OAuth flow for Google authentication.

        Args:
            flow_name: The name of the flow (e.g., 'login', 'calendar').

        Returns:
            The OAuth flow object.
        """
        ...

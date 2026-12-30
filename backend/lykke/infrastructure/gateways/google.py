"""Google Calendar's API."""

import asyncio
from collections.abc import Collection
from datetime import UTC, datetime
from typing import Any
from urllib.parse import urlencode

from google.auth.exceptions import GoogleAuthError, RefreshError, TransportError
from google.auth.transport.requests import Request
from googleapiclient.discovery import build
from googleapiclient.errors import HttpError

from lykke.application.gateways.google_protocol import (
    GoogleCalendarChanges,
    GoogleCalendarGatewayProtocol,
    GoogleCalendarInfo,
    GoogleEvent,
)
from lykke.core.exceptions import (
    GoogleApiDisabledError,
    GoogleConnectionError,
    SyncTokenExpiredError,
    TokenExpiredError,
)
from lykke.domain.entities import AuthTokenEntity, CalendarEntity

_REVOKE_URL = "https://oauth2.googleapis.com/revoke"


class GoogleCalendarGateway(GoogleCalendarGatewayProtocol):
    """Gateway for interacting with Google Calendar API."""

    async def load_changes(
        self,
        calendar: CalendarEntity,
        token: AuthTokenEntity,
        *,
        since: datetime,
        sync_token: str | None,
    ) -> GoogleCalendarChanges:
        """Load what changed since the sync token, or without one, everything since a time."""
        try:
            return await asyncio.to_thread(
                self._load_changes_sync, calendar.platform_id, token, since, sync_token
            )
        except RefreshError as error:
            raise TokenExpiredError("User needs to re-authenticate") from error
        except HttpError as error:
            # 410, or 400 for a sync token Google can't read.
            if sync_token is not None and error.resp.status in (400, 410):
                raise SyncTokenExpiredError from error
            raise

    async def load_events(
        self,
        calendar: CalendarEntity,
        token: AuthTokenEntity,
        event_ids: Collection[str],
    ) -> dict[str, GoogleEvent]:
        """Load events by ID. Those that no longer exist are left out."""
        if not event_ids:
            return {}
        try:
            return await asyncio.to_thread(
                self._load_events_sync, calendar.platform_id, token, event_ids
            )
        except RefreshError as error:
            raise TokenExpiredError("User needs to re-authenticate") from error

    @classmethod
    def _load_changes_sync(
        cls,
        calendar_id: str,
        token: AuthTokenEntity,
        since: datetime,
        sync_token: str | None,
    ) -> GoogleCalendarChanges:
        service = cls._connect(token)
        params: dict[str, Any] = {
            "calendarId": calendar_id,
            "showDeleted": True,
            "maxResults": 2500,
        }
        if sync_token:
            params["syncToken"] = sync_token
        else:
            params["timeMin"] = since.astimezone(UTC).isoformat()

        events, next_sync_token = cls._list_events(service, singleEvents=True, **params)
        recurring, _ = cls._list_events(service, singleEvents=False, **params)
        return GoogleCalendarChanges(
            events=events,
            cancelled_event_ids={
                event["id"] for event in recurring if event.get("status") == "cancelled"
            },
            next_sync_token=next_sync_token,
        )

    @staticmethod
    def _list_events(
        service: Any, **params: Any
    ) -> tuple[list[GoogleEvent], str | None]:
        events: list[GoogleEvent] = []
        while True:
            response = service.events().list(**params).execute()
            events += response.get("items", [])
            if not (page_token := response.get("nextPageToken")):
                return events, response.get("nextSyncToken")
            params["pageToken"] = page_token

    @classmethod
    def _load_events_sync(
        cls, calendar_id: str, token: AuthTokenEntity, event_ids: Collection[str]
    ) -> dict[str, GoogleEvent]:
        service = cls._connect(token)
        events: dict[str, GoogleEvent] = {}
        for event_id in event_ids:
            request = service.events().get(calendarId=calendar_id, eventId=event_id)
            try:
                events[event_id] = request.execute()
            except HttpError as error:
                if error.resp.status not in (404, 410):
                    raise
        return events

    @staticmethod
    def _connect(token: AuthTokenEntity) -> Any:
        credentials = token.google_credentials()
        if credentials.expired and credentials.refresh_token:
            credentials.refresh(Request())
        return build("calendar", "v3", credentials=credentials)

    async def list_calendars(self, token: AuthTokenEntity) -> list[GoogleCalendarInfo]:
        """List every calendar the account can see."""
        try:
            return await asyncio.to_thread(self._list_calendars_sync, token)
        except HttpError as error:
            if error.resp.status == 403:
                raise GoogleApiDisabledError from error
            raise GoogleConnectionError(
                f"Google answered with an error: {error.reason}"
            ) from error
        except (GoogleAuthError, OSError) as error:
            raise GoogleConnectionError(
                f"Couldn't connect to Google: {error}"
            ) from error

    @staticmethod
    def _list_calendars_sync(token: AuthTokenEntity) -> list[GoogleCalendarInfo]:
        service = build("calendar", "v3", credentials=token.google_credentials())
        calendars: list[GoogleCalendarInfo] = []
        page_token: str | None = None
        while True:
            response = service.calendarList().list(pageToken=page_token).execute()
            calendars += [
                GoogleCalendarInfo(
                    platform_id=item["id"],
                    name=item.get("summaryOverride") or item["summary"],
                    is_primary=item.get("primary", False),
                )
                for item in response.get("items", [])
            ]
            page_token = response.get("nextPageToken")
            if not page_token:
                return calendars

    async def revoke(self, token: AuthTokenEntity) -> bool:
        """Ask Google to forget the sign-in. Returns whether it confirmed that."""
        return await asyncio.to_thread(self._revoke_sync, token)

    @staticmethod
    def _revoke_sync(token: AuthTokenEntity) -> bool:
        try:
            response = Request()(
                _REVOKE_URL,
                method="POST",
                body=urlencode({"token": token.refresh_token or token.token}),
                headers={"Content-Type": "application/x-www-form-urlencoded"},
                timeout=10,
            )
        except TransportError:
            return False
        return bool(response.status == 200)

"""A small Google Calendar that behaves like the real one where syncing cares.

Stands in for the API client `googleapiclient.discovery.build` returns, so the real gateway
runs on top of it.
"""

from __future__ import annotations

from datetime import UTC, datetime, timedelta
from typing import Any

import httplib2
from googleapiclient.errors import HttpError


def http_error(status: int) -> HttpError:
    return HttpError(httplib2.Response({"status": status}), b"{}")


class _Request:
    def __init__(self, run: Any) -> None:
        self.execute = run


class FakeGoogleCalendar:
    """Holds single events, and repeating ones as a master plus occurrences."""

    def __init__(self) -> None:
        self.version = 0
        self.items: dict[str, dict[str, Any]] = {}  # single events and occurrences
        self.masters: dict[str, dict[str, Any]] = {}
        self.changed_at: dict[str, int] = {}
        self.expired_tokens_before = 0
        self.fail_with: Exception | None = None
        self.on_list: Any = None
        self.list_calls: list[dict[str, Any]] = []
        self.calendars: list[dict[str, Any]] = []
        self.calendars_error: Exception | None = None

    # What a person does in Google Calendar

    def add(self, event_id: str, name: str, starts_at: datetime) -> None:
        self._save(self.items, event_id, self._event(event_id, name, starts_at))

    def add_weekly(self, event_id: str, name: str, starts_at: datetime, count: int) -> None:
        self._save(
            self.masters,
            event_id,
            {**self._event(event_id, name, starts_at), "recurrence": ["RRULE:FREQ=WEEKLY"]},
        )
        for week in range(count):
            start = starts_at + timedelta(weeks=week)
            occurrence_id = self.occurrence_id(event_id, start)
            self._save(
                self.items,
                occurrence_id,
                {
                    **self._event(occurrence_id, name, start),
                    "iCalUID": f"{event_id}@google.com",
                    "recurringEventId": event_id,
                    "originalStartTime": {"dateTime": start.isoformat()},
                },
            )

    def repeat_weekly(self, event_id: str, count: int) -> None:
        """Make a single event repeat. Its first occurrence then has an ID of its own."""
        event = self.items.pop(event_id)
        starts_at = datetime.fromisoformat(event["start"]["dateTime"])
        self.add_weekly(event_id, event["summary"], starts_at, count)

    def move(self, event_id: str, starts_at: datetime) -> None:
        times = self._event(event_id, "", starts_at)
        event = {**self.items[event_id], "start": times["start"], "end": times["end"]}
        self._save(self.items, event_id, event)

    def cancel(self, event_id: str) -> None:
        """Cancel a single event or one occurrence. Google then sends very little."""
        event = self.items[event_id]
        kept = {
            key: event[key]
            for key in ("id", "recurringEventId", "originalStartTime")
            if key in event
        }
        self._save(self.items, event_id, {**kept, "status": "cancelled"})

    def cancel_series(self, event_id: str) -> None:
        self._save(self.masters, event_id, {"id": event_id, "status": "cancelled"})
        for item_id, item in list(self.items.items()):
            if item.get("recurringEventId") == event_id:
                self.cancel(item_id)

    def change_series(
        self,
        event_id: str,
        *,
        name: str | None = None,
        rule: str | None = None,
        duration: timedelta | None = None,
    ) -> None:
        """Change all events of a series. Moved occurrences stay where they are."""

        def change(event: dict[str, Any]) -> dict[str, Any]:
            event = {**event, "summary": name or event["summary"]}
            if duration is not None:
                starts_at = datetime.fromisoformat(event["start"]["dateTime"])
                event["end"] = {"dateTime": (starts_at + duration).isoformat()}
            return event

        master = change(self.masters[event_id])
        if rule is not None:
            master["recurrence"] = [rule]
        self._save(self.masters, event_id, master)
        for item_id, item in list(self.items.items()):
            if (
                item.get("recurringEventId") == event_id
                and item["status"] != "cancelled"
            ):
                self._save(self.items, item_id, change(item))

    def forget(self, event_id: str) -> None:
        """Lose an event without telling anyone, as if a change was missed."""
        del self.items[event_id]

    @staticmethod
    def occurrence_id(event_id: str, starts_at: datetime) -> str:
        return f"{event_id}_{starts_at.astimezone(UTC):%Y%m%dT%H%M%SZ}"

    @staticmethod
    def _event(event_id: str, name: str, starts_at: datetime) -> dict[str, Any]:
        return {
            "id": event_id,
            "status": "confirmed",
            "summary": name,
            "iCalUID": f"{event_id}@google.com",
            "start": {"dateTime": starts_at.isoformat()},
            "end": {"dateTime": (starts_at + timedelta(hours=1)).isoformat()},
            "created": "2026-01-01T00:00:00Z",
            "updated": "2026-01-01T00:00:00Z",
        }

    def _save(self, where: dict[str, Any], event_id: str, event: dict[str, Any]) -> None:
        self.version += 1
        where[event_id] = event
        self.changed_at[event_id] = self.version

    # The API client

    def events(self) -> FakeGoogleCalendar:
        return self

    def calendarList(self) -> Any:
        return type(
            "_CalendarList",
            (),
            {"list": lambda _self, **_: _Request(self._list_calendars)},
        )()

    def _list_calendars(self) -> dict[str, Any]:
        if self.calendars_error is not None:
            raise self.calendars_error
        return {"items": self.calendars}

    def list(self, **params: Any) -> _Request:
        return _Request(lambda: self._list(params))

    def get(self, *, calendarId: str, eventId: str) -> _Request:
        def run() -> dict[str, Any]:
            if eventId not in self.masters:
                raise http_error(404)
            return self.masters[eventId]

        return _Request(run)

    def _list(self, params: dict[str, Any]) -> dict[str, Any]:
        self.list_calls.append(params)
        if self.on_list is not None:
            self.on_list()
        if self.fail_with is not None:
            raise self.fail_with
        since = 0
        if token := params.get("syncToken"):
            since = int(token)
            if since < self.expired_tokens_before:
                raise http_error(410)
        source = self.items if params["singleEvents"] else self.masters
        return {
            "items": [e for i, e in source.items() if self.changed_at[i] > since],
            "nextSyncToken": str(self.version),
        }

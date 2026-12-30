"""How Google's events become calendar entries and series."""

from datetime import UTC, date, datetime
from typing import Any
from uuid import uuid4

import pytest
from freezegun import freeze_time

from lykke.application.commands.calendar.google_events import (
    CalendarChanges,
    find_recurring_event_ids,
    parse_frequency,
    parse_timestamp,
    read_changes,
)
from lykke.application.gateways.google_protocol import GoogleCalendarChanges
from lykke.core.utils.dates import DayClock
from lykke.domain.entities import CalendarEntity, CalendarEntrySeriesEntity
from lykke.domain.value_objects import EventCategory, TaskFrequency

STANDUP = {
    "id": "standup",
    "summary": "Standup",
    "start": {"dateTime": "2026-02-02T08:15:00Z"},
    "end": {"dateTime": "2026-02-02T08:30:00Z"},
    "recurrence": ["RRULE:FREQ=DAILY"],
}


def _event(event_id: str = "event", **fields: Any) -> dict[str, Any]:
    return {
        "id": event_id,
        "summary": "Dentist",
        "status": "confirmed",
        "start": {"dateTime": "2026-02-04T08:15:00Z"},
        "end": {"dateTime": "2026-02-04T08:45:00Z"},
        "created": "2026-02-02T08:15:37.614Z",
        "updated": "2026-02-02T08:15:37.614Z",
        **fields,
    }


def _read(
    *events: dict[str, Any],
    recurring_events: dict[str, Any] | None = None,
    cancelled: set[str] | None = None,
    timezone: str | None = "UTC",
) -> CalendarChanges:
    calendar = CalendarEntity(
        name="Me",
        auth_token_id=uuid4(),
        platform_id="me@example.com",
        platform="google",
        default_event_category=EventCategory.WORK,
    )
    return read_changes(
        calendar,
        GoogleCalendarChanges(
            events=list(events),
            cancelled_event_ids=cancelled or set(),
            next_sync_token=None,
        ),
        recurring_events or {},
        day_clock=DayClock(timezone),
    )


def _series_id(platform_id: str) -> Any:
    return CalendarEntrySeriesEntity.id_from_platform("google", platform_id)


def test_reads_a_single_event() -> None:
    changes = _read(_event())

    [entry] = changes.entries
    assert entry.name == "Dentist"
    assert entry.starts_at == datetime(2026, 2, 4, 8, 15, tzinfo=UTC)
    assert entry.ends_at == datetime(2026, 2, 4, 8, 45, tzinfo=UTC)
    assert entry.frequency == TaskFrequency.ONCE
    assert entry.category == EventCategory.WORK
    assert entry.calendar_entry_series_id is None
    assert changes.series == []


@pytest.mark.parametrize("summary", ["   ", None])
def test_names_events_without_a_title(summary: str | None) -> None:
    assert _read(_event(summary=summary)).entries[0].name == "(no title)"


def test_all_day_events_take_the_whole_day_where_the_owner_is() -> None:
    changes = _read(
        _event(start={"date": "2026-02-04"}, end={"date": "2026-02-05"}),
        timezone="America/Chicago",
    )

    [entry] = changes.entries
    assert entry.starts_at == datetime(2026, 2, 4, 6, 0, tzinfo=UTC)
    assert entry.date == date(2026, 2, 4)
    assert entry.ends_at == datetime(2026, 2, 6, 5, 59, 59, 999999, tzinfo=UTC)


@pytest.mark.parametrize(
    "occurrence",
    [
        _event("standup_20260204T081500Z"),
        _event("anything", recurringEventId="standup"),
    ],
)
def test_occurrences_belong_to_their_repeating_event(
    occurrence: dict[str, Any],
) -> None:
    assert find_recurring_event_ids([occurrence, _event()]) == {"standup"}

    changes = _read(occurrence, recurring_events={"standup": STANDUP})

    [entry] = changes.entries
    [series] = changes.series
    assert entry.calendar_entry_series_id == series.id == _series_id("standup")
    assert entry.frequency == TaskFrequency.DAILY
    assert series.name == "Standup"
    assert series.recurrence == ["RRULE:FREQ=DAILY"]
    assert series.event_category == EventCategory.WORK


def test_groups_occurrences_google_does_not_link() -> None:
    fields = {
        "iCalUID": "standup@google.com",
        "originalStartTime": {"dateTime": "2026-02-04T08:15:00Z"},
    }
    older = _event("a", summary="Old", updated="2026-01-01T00:00:00Z", **fields)
    newer = _event("b", summary="New", updated="2026-01-02T00:00:00Z", **fields)

    changes = _read(newer, older)

    [series] = changes.series
    assert series.platform_id == "standup@google.com"
    assert series.name == "New"
    assert {e.calendar_entry_series_id for e in changes.entries} == {series.id}
    assert changes.cancelled_series_ids == set()


@pytest.mark.parametrize(
    ("original_start", "moved"),
    [("2026-02-04T08:00:00Z", True), ("2026-02-04T08:15:00Z", False), (None, False)],
)
def test_knows_which_occurrences_were_moved(
    original_start: str | None, moved: bool
) -> None:
    fields = (
        {"originalStartTime": {"dateTime": original_start}} if original_start else {}
    )
    changes = _read(
        _event("a", recurringEventId="standup", **fields),
        recurring_events={"standup": STANDUP},
    )

    assert changes.entries[0].is_instance_exception is moved


def test_reports_cancelled_events_separately() -> None:
    changes = _read({"id": "lunch", "status": "cancelled"}, cancelled={"lunch"})

    assert changes.entries == []
    assert changes.cancelled_platform_ids == ["lunch"]


@pytest.mark.parametrize(
    "recurring_events", [{}, {"standup": {"id": "standup", "status": "cancelled"}}]
)
def test_a_series_is_over_when_its_repeating_event_is_gone(
    recurring_events: dict[str, Any],
) -> None:
    changes = _read(
        {
            "id": "standup_20260204T081500Z",
            "recurringEventId": "standup",
            "status": "cancelled",
        },
        recurring_events=recurring_events,
    )

    assert changes.series == []
    assert changes.cancelled_series_ids == {_series_id("standup")}


@pytest.mark.parametrize(
    ("rule", "frequency"),
    [
        ("FREQ=DAILY", TaskFrequency.DAILY),
        ("FREQ=WEEKLY", TaskFrequency.WEEKLY),
        ("FREQ=WEEKLY;BYDAY=MO", TaskFrequency.WEEKLY),
        ("FREQ=WEEKLY;BYDAY=MO,TU", TaskFrequency.BI_WEEKLY),
        ("FREQ=WEEKLY;BYDAY=MO,TU,WE", TaskFrequency.CUSTOM_WEEKLY),
        ("FREQ=WEEKLY;BYDAY=MO,TU,WE,TH,FR", TaskFrequency.WEEK_DAYS),
        ("FREQ=WEEKLY;BYDAY=SA,SU", TaskFrequency.WEEKEND_DAYS),
        ("FREQ=MONTHLY", TaskFrequency.MONTHLY),
        ("FREQ=YEARLY", TaskFrequency.YEARLY),
    ],
)
def test_parse_frequency(rule: str, frequency: TaskFrequency) -> None:
    assert parse_frequency(["EXDATE:20260101", f"RRULE:{rule}"]) == frequency


@pytest.mark.parametrize("value", ["2026-02-02T08:15:37.614Z", "2026-02-02T08:15:37.614"])
def test_parse_timestamp(value: str) -> None:
    assert parse_timestamp(value) == datetime(2026, 2, 2, 8, 15, 37, 614000, tzinfo=UTC)


@pytest.mark.parametrize("value", ["0000-12-31T00:00:00.000Z", None])
def test_uses_now_for_timestamps_google_got_wrong(value: str | None) -> None:
    with freeze_time("2026-02-02 09:00:00+00:00", real_asyncio=True):
        assert parse_timestamp(value) == datetime(2026, 2, 2, 9, 0, tzinfo=UTC)

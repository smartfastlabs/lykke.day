"""Turning Google's events into calendar entries and series."""

import re
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import UTC, datetime
from uuid import UUID
from zoneinfo import ZoneInfo

from lykke.application.gateways.google_protocol import (
    GoogleCalendarChanges,
    GoogleEvent,
)
from lykke.domain import value_objects
from lykke.domain.entities import (
    CalendarEntity,
    CalendarEntryEntity,
    CalendarEntrySeriesEntity,
)


@dataclass(frozen=True)
class CalendarChanges:
    """What to save for a calendar."""

    entries: list[CalendarEntryEntity]
    cancelled_platform_ids: list[str]
    series: list[CalendarEntrySeriesEntity]
    cancelled_series_ids: set[UUID]


def find_recurring_event_ids(events: Iterable[GoogleEvent]) -> set[str]:
    """Find the repeating events that these are occurrences of."""
    return {
        recurring_event_id
        for event in events
        if (recurring_event_id := _recurring_event_id(event))
    }


def read_changes(
    calendar: CalendarEntity,
    changes: GoogleCalendarChanges,
    recurring_events: Mapping[str, GoogleEvent],
    *,
    user_timezone: str | None,
) -> CalendarChanges:
    """Read Google's changes.

    Args:
        calendar: The calendar the changes are for.
        changes: The changes.
        recurring_events: The repeating events behind the changes, by ID. Google has the
            rule and the current name there, and doesn't have it if it no longer exists.
        user_timezone: The timezone for events that don't have one.
    """
    entries: list[CalendarEntryEntity] = []
    cancelled_platform_ids: list[str] = []
    series: dict[UUID, CalendarEntrySeriesEntity] = {}
    cancelled_series_ids = {_series_id(i) for i in changes.cancelled_event_ids}

    for recurring_event_id in find_recurring_event_ids(changes.events):
        recurring_event = recurring_events.get(recurring_event_id)
        if recurring_event is None or recurring_event.get("status") == "cancelled":
            cancelled_series_ids.add(_series_id(recurring_event_id))
            continue
        found = _read_series(
            calendar,
            recurring_event,
            platform_id=recurring_event_id,
            user_timezone=user_timezone,
        )
        series[found.id] = found

    for event in changes.events:
        if event.get("status") == "cancelled":
            cancelled_platform_ids.append(event["id"])
            continue
        series_platform_id = _recurring_event_id(event)
        recurring_event = recurring_events.get(series_platform_id or "")
        if not series_platform_id and _is_occurrence(event) and event.get("iCalUID"):
            # Google didn't say which event this repeats, so group them by what they share.
            series_platform_id = str(event["iCalUID"])
            found = _read_series(
                calendar,
                event,
                platform_id=series_platform_id,
                user_timezone=user_timezone,
            )
            newest = series.get(found.id)
            if newest is None or found.updated_at > newest.updated_at:
                series[found.id] = found
        entries.append(
            _read_entry(
                calendar,
                event,
                recurring_event=recurring_event,
                series_platform_id=series_platform_id,
                user_timezone=user_timezone,
            )
        )

    return CalendarChanges(
        entries=entries,
        cancelled_platform_ids=cancelled_platform_ids,
        series=list(series.values()),
        cancelled_series_ids=cancelled_series_ids,
    )


def _read_entry(
    calendar: CalendarEntity,
    event: GoogleEvent,
    *,
    recurring_event: GoogleEvent | None,
    series_platform_id: str | None,
    user_timezone: str | None,
) -> CalendarEntryEntity:
    timezone = event.get("timeZone") or user_timezone or "UTC"
    starts_at = _parse_time(event.get("start"), timezone)
    original_starts_at = (
        _parse_time(event["originalStartTime"], timezone)
        if event.get("originalStartTime")
        else None
    )
    recurrence = event.get("recurrence") or (recurring_event or {}).get("recurrence")
    return CalendarEntryEntity(
        user_id=calendar.user_id,
        calendar_id=calendar.id,
        calendar_entry_series_id=(
            _series_id(series_platform_id) if series_platform_id else None
        ),
        platform_id=event["id"],
        platform="google",
        status=event.get("status", "confirmed"),
        name=_name(event),
        starts_at=starts_at,
        ends_at=_parse_time(event.get("end"), timezone, end_of_day=True),
        frequency=parse_frequency(recurrence),
        created_at=parse_timestamp(event.get("created")),
        updated_at=parse_timestamp(event.get("updated")),
        timezone=event.get("start", {}).get("timeZone") or user_timezone,
        user_timezone=user_timezone,
        category=calendar.default_event_category,
        is_instance_exception=(
            series_platform_id is not None
            and original_starts_at is not None
            and original_starts_at != starts_at
        ),
        ical_uid=event.get("iCalUID") or None,
        original_starts_at=original_starts_at,
        recurring_platform_id=_recurring_event_id(event),
    )


def _read_series(
    calendar: CalendarEntity,
    event: GoogleEvent,
    *,
    platform_id: str,
    user_timezone: str | None,
) -> CalendarEntrySeriesEntity:
    timezone = event.get("timeZone") or user_timezone or "UTC"
    recurrence = event.get("recurrence") or []
    return CalendarEntrySeriesEntity(
        id=_series_id(platform_id),
        user_id=calendar.user_id,
        calendar_id=calendar.id,
        name=_name(event),
        platform_id=platform_id,
        platform="google",
        frequency=parse_frequency(recurrence),
        event_category=calendar.default_event_category,
        recurrence=recurrence,
        starts_at=_parse_time(event.get("start"), timezone),
        ends_at=_parse_time(event.get("end"), timezone, end_of_day=True),
        created_at=parse_timestamp(event.get("created")),
        updated_at=parse_timestamp(event.get("updated")),
        ical_uid=event.get("iCalUID") or None,
    )


def _series_id(platform_id: str) -> UUID:
    return CalendarEntrySeriesEntity.id_from_platform("google", platform_id)


def _recurring_event_id(event: GoogleEvent) -> str | None:
    """Get the ID of the repeating event this belongs to."""
    if recurring_event_id := event.get("recurringEventId"):
        return str(recurring_event_id)
    event_id: str = event["id"]
    # An occurrence's ID is the repeating event's plus its start.
    if match := re.search(r"_\d{8}T\d{6}Z?$", event_id):
        return event_id[: match.start()]
    return event_id if event.get("recurrence") else None


def _is_occurrence(event: GoogleEvent) -> bool:
    return bool(event.get("originalStartTime"))


def _name(event: GoogleEvent) -> str:
    return (event.get("summary") or "").strip() or "(no title)"


def parse_timestamp(value: str | None) -> datetime:
    """Parse when an event was made or changed. Google sometimes sends year 0."""
    if not value:
        return datetime.now(UTC)
    try:
        parsed = datetime.fromisoformat(value)
    except ValueError:
        return datetime.now(UTC)
    return (parsed if parsed.tzinfo else parsed.replace(tzinfo=UTC)).astimezone(UTC)


def _parse_time(
    value: dict[str, str] | None, timezone: str, *, end_of_day: bool = False
) -> datetime:
    """Parse a start or end, which is only a date for events that take all day."""
    if value and (date := value.get("date")):
        return datetime.combine(
            datetime.fromisoformat(date).date(),
            datetime.max.time() if end_of_day else datetime.min.time(),
            tzinfo=ZoneInfo(timezone),
        ).astimezone(UTC)
    return parse_timestamp(value.get("dateTime") if value else None)


def parse_frequency(
    recurrence: list[str] | None,
) -> value_objects.TaskFrequency:
    """Work out how often an event repeats.

    Args:
        recurrence: List of RRULE strings from Google Calendar event.
                   Example: ["RRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR"]

    Returns:
        The appropriate TaskFrequency enum value.
    """
    if not recurrence:
        return value_objects.TaskFrequency.ONCE

    for rule in recurrence:
        if not rule.startswith("RRULE:"):
            continue

        # Extract FREQ value
        freq_match = re.search(r"FREQ=(\w+)", rule)
        if not freq_match:
            continue

        freq = freq_match.group(1).upper()

        if freq == "DAILY":
            return value_objects.TaskFrequency.DAILY
        elif freq == "WEEKLY":
            # Check if it's a custom weekly schedule (multiple specific days)
            byday_match = re.search(r"BYDAY=([A-Z,]+)", rule)
            if byday_match:
                days = set(byday_match.group(1).split(","))
                # If more than one day specified, it's a custom weekly schedule
                if days == {"MO", "TU", "WE", "TH", "FR"}:
                    return value_objects.TaskFrequency.WEEK_DAYS
                elif days == {"SA", "SU"}:
                    return value_objects.TaskFrequency.WEEKEND_DAYS
                elif len(days) == 1:
                    return value_objects.TaskFrequency.WEEKLY
                elif len(days) == 2:
                    return value_objects.TaskFrequency.BI_WEEKLY
                return value_objects.TaskFrequency.CUSTOM_WEEKLY
            return value_objects.TaskFrequency.WEEKLY
        elif freq == "MONTHLY":
            return value_objects.TaskFrequency.MONTHLY
        elif freq == "YEARLY":
            return value_objects.TaskFrequency.YEARLY

    return value_objects.TaskFrequency.ONCE

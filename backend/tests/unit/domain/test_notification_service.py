"""Unit tests for notification domain service."""

import datetime
from datetime import UTC
from uuid import uuid4

from lykke.application.notifications import (
    build_notification_payload_for_calendar_entry_change,
)
from lykke.domain import value_objects
from lykke.domain.entities import CalendarEntity, CalendarEntryEntity


def test_build_for_calendar_entry_change_created() -> None:
    """Test building notification payload for calendar entry created event."""

    calendar = CalendarEntity(
        name="Test Calendar",
        platform="google",
        platform_id="cal123",
        auth_token_id=uuid4(),
    )
    entry = CalendarEntryEntity(
        calendar_id=calendar.id,
        name="Test Event",
        starts_at=datetime.datetime(2025, 11, 27, 12, 0, 0, tzinfo=UTC),
        ends_at=datetime.datetime(2025, 11, 27, 13, 0, 0, tzinfo=UTC),
        platform_id="event123",
        platform="google",
        status="confirmed",
        frequency=value_objects.TaskFrequency.ONCE,
    )

    payload = build_notification_payload_for_calendar_entry_change("created", entry)

    assert payload.title == "Calendar event created"
    assert payload.body == "Test Event"
    assert payload.data["change_type"] == "created"
    assert payload.data["calendar_entry_id"] == str(entry.id)
    assert payload.data["calendar_entry"]["name"] == "Test Event"


def test_build_for_calendar_entry_change_edited() -> None:
    """Test building notification payload for calendar entry edited event."""

    calendar = CalendarEntity(
        name="Test Calendar",
        platform="google",
        platform_id="cal123",
        auth_token_id=uuid4(),
    )
    entry = CalendarEntryEntity(
        calendar_id=calendar.id,
        name="Updated Event",
        starts_at=datetime.datetime(2025, 11, 27, 14, 0, 0, tzinfo=UTC),
        ends_at=datetime.datetime(2025, 11, 27, 15, 0, 0, tzinfo=UTC),
        platform_id="event123",
        platform="google",
        status="confirmed",
        frequency=value_objects.TaskFrequency.ONCE,
    )

    payload = build_notification_payload_for_calendar_entry_change("edited", entry)

    assert payload.title == "Calendar event edited"
    assert payload.body == "Updated Event"
    assert payload.data["change_type"] == "edited"
    assert payload.data["calendar_entry_id"] == str(entry.id)


def test_build_for_calendar_entry_change_deleted() -> None:
    """Test building notification payload for calendar entry deleted event."""

    entry_snapshot = {
        "id": str(uuid4()),
        "name": "Deleted Event",
        "starts_at": "2025-11-27T12:00:00+00:00",
        "ends_at": "2025-11-27T13:00:00+00:00",
        "calendar_id": str(uuid4()),
        "platform_id": "event123",
        "status": "confirmed",
    }

    payload = build_notification_payload_for_calendar_entry_change(
        "deleted", entry_snapshot
    )

    assert payload.title == "Calendar event deleted"
    assert payload.body == "Deleted Event"
    assert payload.data["change_type"] == "deleted"
    assert payload.data["calendar_entry_id"] == entry_snapshot["id"]
    assert payload.data["calendar_entry"]["name"] == "Deleted Event"

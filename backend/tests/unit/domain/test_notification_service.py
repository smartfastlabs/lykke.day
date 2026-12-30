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

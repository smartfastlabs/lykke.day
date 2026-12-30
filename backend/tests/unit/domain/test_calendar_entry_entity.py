"""Which day a calendar entry is on, and whether it takes all of it."""

from datetime import datetime, timedelta
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from lykke.core.utils.dates import DayClock
from lykke.domain.entities import CalendarEntryEntity
from lykke.domain.value_objects import TaskFrequency

CHICAGO = "America/Chicago"


@pytest.mark.parametrize(
    ("starts_at", "length", "expected", "is_all_day"),
    [
        ("2025-11-27T10:00", timedelta(hours=1), 27, False),
        ("2025-11-27T23:30", timedelta(hours=1), 27, False),
        # Still the same evening.
        ("2025-11-28T00:00", timedelta(hours=1), 27, False),
        ("2025-11-28T02:30", timedelta(hours=1), 27, False),
        ("2025-11-28T03:00", timedelta(hours=1), 28, False),
        # All day, so it starts at midnight without being late.
        ("2025-11-28T00:00", timedelta(days=1), 28, True),
        ("2025-11-28T00:00", timedelta(days=3), 28, True),
        # The clocks go forward, so this day is an hour short.
        ("2026-03-08T00:00", timedelta(hours=23), 8, True),
    ],
)
def test_date_follows_when_the_day_starts(
    starts_at: str, length: timedelta, expected: int, is_all_day: bool
) -> None:
    start = datetime.fromisoformat(starts_at).replace(tzinfo=ZoneInfo(CHICAGO))
    entry = CalendarEntryEntity(
        name="Entry",
        calendar_id=uuid4(),
        platform_id="entry",
        platform="testing",
        status="confirmed",
        starts_at=start,
        ends_at=start + length,
        frequency=TaskFrequency.ONCE,
        day_clock=DayClock(CHICAGO),
    )
    assert entry.date == start.date().replace(day=expected)
    assert entry.is_all_day(DayClock(CHICAGO)) == is_all_day

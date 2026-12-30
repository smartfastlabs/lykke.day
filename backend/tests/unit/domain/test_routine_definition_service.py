"""Unit tests for routine domain service."""

import datetime

import pytest

from lykke.domain.value_objects.routine_definition import DayOfWeek, RecurrenceSchedule
from lykke.domain.value_objects.task import TaskFrequency


@pytest.mark.parametrize(
    ("date", "weekdays", "expected"),
    [
        (datetime.date(2025, 11, 24), [0, 1, 2, 3, 4], True),  # Monday
        (datetime.date(2025, 11, 25), [0, 1, 2, 3, 4], True),  # Tuesday
        (datetime.date(2025, 11, 26), [0, 1, 2, 3, 4], True),  # Wednesday
        (datetime.date(2025, 11, 27), [0, 1, 2, 3, 4], True),  # Thursday
        (datetime.date(2025, 11, 28), [0, 1, 2, 3, 4], True),  # Friday
        (datetime.date(2025, 11, 29), [0, 1, 2, 3, 4], False),  # Saturday
        (datetime.date(2025, 11, 30), [0, 1, 2, 3, 4], False),  # Sunday
        (datetime.date(2025, 11, 29), [5, 6], True),  # Saturday
        (datetime.date(2025, 11, 30), [5, 6], True),  # Sunday
    ],
)
def test_is_routine_active_with_weekdays(
    date: datetime.date, weekdays: list[int], expected: bool
) -> None:
    """Test is_active_for_date with specific weekdays."""
    schedule = RecurrenceSchedule(
        frequency=TaskFrequency.WEEKLY,
        weekdays=[DayOfWeek(d) for d in weekdays],
    )
    result = schedule.is_active_for_date(date)
    assert result == expected


def test_is_routine_active_no_weekdays() -> None:
    """Test is_active_for_date returns True when no weekdays specified."""
    schedule = RecurrenceSchedule(frequency=TaskFrequency.DAILY, weekdays=None)
    result = schedule.is_active_for_date(datetime.date(2025, 11, 27))
    assert result is True


@pytest.mark.parametrize(
    "frequency",
    [
        TaskFrequency.DAILY,
        TaskFrequency.WEEKLY,
        TaskFrequency.MONTHLY,
        TaskFrequency.YEARLY,
    ],
)
def test_is_routine_active_all_frequencies_no_weekdays(
    frequency: TaskFrequency,
) -> None:
    """Test is_active_for_date with all frequencies when no weekdays."""
    schedule = RecurrenceSchedule(frequency=frequency, weekdays=None)
    result = schedule.is_active_for_date(datetime.date(2025, 11, 27))
    assert result is True


@pytest.mark.parametrize("year", [2027, 2028])
@pytest.mark.parametrize(
    ("day_number", "month", "day"), [(1, 1, 1), (60, 3, 1), (365, 12, 31)]
)
def test_day_of_the_year_is_the_same_date_in_leap_years(
    year: int, day_number: int, month: int, day: int
) -> None:
    schedule = RecurrenceSchedule(
        frequency=TaskFrequency.YEARLY, day_number=day_number
    )
    first = datetime.date(year, 1, 1)
    dates = [first + datetime.timedelta(days=offset) for offset in range(365 + (year == 2028))]
    active = [date for date in dates if schedule.is_active_for_date(date)]
    assert active == [datetime.date(year, month, day)]

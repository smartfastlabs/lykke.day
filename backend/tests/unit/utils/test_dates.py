"""Unit tests for date utility functions."""

import datetime
from datetime import UTC
from zoneinfo import ZoneInfo

import pytest
from freezegun import freeze_time

from lykke.core.utils.dates import (
    DayClock,
    get_current_datetime,
    get_current_time,
)

USER_TIMEZONE = "America/Chicago"


@pytest.mark.parametrize(
    ("frozen_time", "expected_datetime"),
    [
        (
            "2025-11-27 12:00:00+00:00",
            datetime.datetime(2025, 11, 27, 12, 0, 0, tzinfo=UTC),
        ),
        (
            "2025-11-27 00:00:00+00:00",
            datetime.datetime(2025, 11, 27, 0, 0, 0, tzinfo=UTC),
        ),
    ],
)
def test_get_current_datetime(
    frozen_time: str, expected_datetime: datetime.datetime
) -> None:
    """Test get_current_datetime returns correct datetime in UTC."""
    with freeze_time(frozen_time, real_asyncio=True):
        result = get_current_datetime()
        assert result == expected_datetime
        assert result.tzinfo == UTC


def test_get_current_time(test_date: datetime.date) -> None:
    """Test get_current_time returns correct time in user timezone."""
    # test_date fixture freezes time, so we can test get_current_time
    with freeze_time("2025-11-27 14:30:00-06:00", real_asyncio=True):
        result = get_current_time(USER_TIMEZONE)
        assert result.hour == 14
        assert result.minute == 30
        assert result.second == 0


@pytest.mark.parametrize(
    ("moment", "day_starts_at", "expected"),
    [
        ("2025-11-27 23:59:59", "03:00", "2025-11-27"),
        # Up late, so it's still the same day.
        ("2025-11-28 00:00:00", "03:00", "2025-11-27"),
        ("2025-11-28 02:59:59", "03:00", "2025-11-27"),
        ("2025-11-28 03:00:00", "03:00", "2025-11-28"),
        ("2025-11-28 00:00:00", "00:00", "2025-11-28"),
        ("2025-11-28 04:30:00", "05:00", "2025-11-27"),
        ("2026-01-01 01:00:00", "03:00", "2025-12-31"),
        # The clocks go from 02:00 to 03:00, and back from 02:00 to 01:00.
        ("2025-03-09 01:59:00", "02:30", "2025-03-08"),
        ("2025-03-09 03:00:00", "02:30", "2025-03-09"),
        ("2025-11-02 01:30:00", "03:00", "2025-11-01"),
    ],
)
def test_a_day_starts_when_the_user_says(
    moment: str, day_starts_at: str, expected: str
) -> None:
    clock = DayClock(USER_TIMEZONE, datetime.time.fromisoformat(day_starts_at))
    local = datetime.datetime.fromisoformat(moment).replace(
        tzinfo=ZoneInfo(USER_TIMEZONE)
    )
    assert clock.date_of(local.astimezone(UTC)) == datetime.date.fromisoformat(expected)


def test_today_and_tomorrow_follow_the_clock() -> None:
    clock = DayClock(USER_TIMEZONE)
    with freeze_time("2025-11-28 01:00:00-06:00", real_asyncio=True):
        assert clock.today() == datetime.date(2025, 11, 27)
        assert clock.tomorrow() == datetime.date(2025, 11, 28)


@pytest.mark.parametrize(
    ("time", "expected"),
    [
        ("03:00", "2025-11-27 03:00"),
        ("23:00", "2025-11-27 23:00"),
        ("01:00", "2025-11-28 01:00"),
    ],
)
def test_a_time_in_the_small_hours_is_at_the_end_of_the_day(
    time: str, expected: str
) -> None:
    moment = DayClock(USER_TIMEZONE).at(
        datetime.date(2025, 11, 27), datetime.time.fromisoformat(time)
    )
    assert f"{moment:%Y-%m-%d %H:%M}" == expected
    assert moment.tzinfo == ZoneInfo(USER_TIMEZONE)


def test_bounds_are_in_utc() -> None:
    assert DayClock(USER_TIMEZONE).bounds(datetime.date(2025, 11, 27)) == (
        datetime.datetime(2025, 11, 27, 9, tzinfo=UTC),
        datetime.datetime(2025, 11, 28, 9, tzinfo=UTC),
    )


def test_a_day_is_an_hour_short_when_the_clocks_change() -> None:
    start, end = DayClock(USER_TIMEZONE).bounds(datetime.date(2025, 3, 8))
    assert end - start == datetime.timedelta(hours=23)


def test_a_time_that_the_clocks_skip_is_still_during_the_day() -> None:
    clock = DayClock("America/Chicago")
    day = datetime.date(2026, 3, 7)

    moment = clock.at(day, datetime.time(2, 30))

    assert moment.astimezone(UTC) == datetime.datetime(2026, 3, 8, 7, 30, tzinfo=UTC)
    assert clock.date_of(moment) == day

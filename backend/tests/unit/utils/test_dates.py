"""Unit tests for date utility functions."""

import datetime
from datetime import UTC

import pytest
from freezegun import freeze_time

from lykke.core.utils.dates import (
    get_current_date,
    get_current_datetime,
    get_current_time,
    get_tomorrows_date,
    get_utc_day_bounds,
)

USER_TIMEZONE = "America/Chicago"


@pytest.mark.parametrize(
    ("frozen_time", "expected_date"),
    [
        ("2025-11-27 00:00:00-06:00", datetime.date(2025, 11, 27)),
        ("2025-11-27 23:59:59-06:00", datetime.date(2025, 11, 27)),
        ("2025-12-31 12:00:00-06:00", datetime.date(2025, 12, 31)),
        ("2026-01-01 00:00:00-06:00", datetime.date(2026, 1, 1)),
    ],
)
def test_get_current_date(frozen_time: str, expected_date: datetime.date) -> None:
    """Test get_current_date returns correct date in user timezone."""
    with freeze_time(frozen_time, real_asyncio=True):
        result = get_current_date(USER_TIMEZONE)
        assert result == expected_date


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


def test_get_tomorrows_date(test_date: datetime.date) -> None:
    """Test get_tomorrows_date returns tomorrow's date."""
    # test_date fixture freezes time to 2025-11-27
    with freeze_time("2025-11-27 00:00:00-06:00", real_asyncio=True):
        result = get_tomorrows_date(USER_TIMEZONE)
        assert result == datetime.date(2025, 11, 28)


def test_get_utc_day_bounds_uses_user_timezone() -> None:
    """Local-day bounds should be converted to UTC correctly."""
    start, end = get_utc_day_bounds(
        datetime.date(2025, 11, 27), timezone="America/Chicago"
    )

    assert start == datetime.datetime(2025, 11, 27, 6, 0, 0, tzinfo=UTC)
    assert end == datetime.datetime(2025, 11, 28, 6, 0, 0, tzinfo=UTC)

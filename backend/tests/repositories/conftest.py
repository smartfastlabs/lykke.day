"""Fixtures for repository tests."""

import datetime
from datetime import UTC
from zoneinfo import ZoneInfo

import pytest_asyncio

from lykke.core.utils.dates import DayClock
from lykke.domain.entities import (
    AuthTokenEntity,
    CalendarEntity,
    CalendarEntryEntity,
)
from lykke.domain.value_objects.task import TaskFrequency
from lykke.infrastructure.repositories import (
    AuthTokenRepository,
    CalendarRepository,
)

USER_TIMEZONE = "America/Chicago"


@pytest_asyncio.fixture
async def test_auth_token():
    """Create an auth token."""
    auth_token_repo = AuthTokenRepository()
    auth_token = AuthTokenEntity(
        platform="google",
        token="test_token",
    )
    return await auth_token_repo.put(auth_token)


@pytest_asyncio.fixture
async def test_calendar(test_auth_token):
    """Create a calendar."""
    calendar_repo = CalendarRepository()
    calendar = CalendarEntity(
        name="Test Calendar",
        auth_token_id=test_auth_token.id,
        platform="google",
        platform_id="test-calendar",
    )
    return await calendar_repo.put(calendar)


@pytest_asyncio.fixture
async def test_calendar_entry(test_date, test_calendar):
    """Create a test calendar entry."""
    # Create datetime in user timezone, then convert to UTC
    starts_at = datetime.datetime.combine(
        test_date,
        datetime.time(hour=2),
        tzinfo=ZoneInfo(USER_TIMEZONE),
    ).astimezone(UTC)
    return CalendarEntryEntity(
        name="Test Calendar Entry",
        frequency=TaskFrequency.ONCE,
        calendar_id=test_calendar.id,
        platform_id="test-id",
        platform="testing",
        status="status",
        starts_at=starts_at,
        day_clock=DayClock(USER_TIMEZONE),
    )


@pytest_asyncio.fixture
async def clear_repos():
    """Clear all repositories - placeholder for now."""
    # This is a no-op for now, but can be implemented if needed
    yield

"""Global pytest configuration and fixtures shared across all tests."""

import datetime
import shutil
from datetime import UTC

import pytest
from freezegun import freeze_time

from lykke.core.config import app_config
from lykke.core.utils.dates import DayClock
from lykke.domain.value_objects import UserSettings
from lykke.infrastructure.database.migrations import migrate


@pytest.fixture(scope="session")
def empty_database(tmp_path_factory):
    """A database that only has its tables."""
    folder = tmp_path_factory.mktemp("database")
    with pytest.MonkeyPatch.context() as patch:
        # It's frozen, so patch.setattr is refused.
        patch.setitem(vars(app_config), "DATA_DIR", folder)
        migrate()
    return folder / "lykke.db"


@pytest.fixture(autouse=True)
def database(empty_database, tmp_path, monkeypatch):
    """Give every test its own database and settings, and keep them away from the real ones."""
    path = tmp_path / "lykke.db"
    shutil.copy(empty_database, path)
    monkeypatch.setitem(vars(app_config), "DATA_DIR", tmp_path)
    return path


@pytest.fixture
def user_settings() -> UserSettings:
    """What handlers are told about the person using Lykke."""
    return UserSettings(
        name="Test", template_defaults=["default"] * 5 + ["weekend", "weekend"]
    )


@pytest.fixture
def today():
    """Get current date."""
    return DayClock().today()


@pytest.fixture
def test_date():
    """Fixed test date for consistent testing."""
    with freeze_time(
        "2025-11-27 00:00:00-6:00",
        real_asyncio=True,
    ):
        yield datetime.date(2025, 11, 27)


@pytest.fixture
def test_date_tomorrow(test_date):
    """Test date for tomorrow."""
    return test_date + datetime.timedelta(days=1)


@pytest.fixture
def test_date_yesterday(test_date):
    """Test date for yesterday."""
    return test_date - datetime.timedelta(days=1)


@pytest.fixture
def test_datetime_noon():
    """Fixed test datetime at noon UTC for consistent testing."""
    with freeze_time(
        "2025-11-27 12:00:00-6:00",
        real_asyncio=True,
    ):
        yield datetime.datetime(2025, 11, 27, 12, 0, 0, tzinfo=UTC)


@pytest.fixture
def test_datetime_morning():
    """Fixed test datetime in the morning UTC for consistent testing."""
    with freeze_time(
        "2025-11-27 08:00:00-6:00",
        real_asyncio=True,
    ):
        yield datetime.datetime(2025, 11, 27, 8, 0, 0, tzinfo=UTC)


@pytest.fixture
def test_datetime_evening():
    """Fixed test datetime in the evening UTC for consistent testing."""
    with freeze_time(
        "2025-11-27 18:00:00-6:00",
        real_asyncio=True,
    ):
        yield datetime.datetime(2025, 11, 27, 18, 0, 0, tzinfo=UTC)


@pytest.fixture(scope="module")
def vcr_config():
    """Default VCR configuration for recorded HTTP interactions."""
    return {
        "filter_headers": ["authorization", "x-api-key"],
        "record_mode": "once",
        "match_on": ["method", "scheme", "host", "port", "path", "query", "body"],
    }

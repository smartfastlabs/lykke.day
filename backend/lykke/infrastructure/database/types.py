"""Column types for what SQLite can't store by itself."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import DateTime
from sqlalchemy.types import TypeDecorator

from lykke.core.utils.dates import ensure_utc


class UtcDateTime(TypeDecorator[datetime]):
    """A moment in time. SQLite has no time zones, so it's always stored in UTC."""

    impl = DateTime
    cache_ok = True

    def process_bind_param(
        self, value: datetime | None, dialect: Any
    ) -> datetime | None:
        """Convert to UTC."""
        utc = ensure_utc(value)
        return utc.replace(tzinfo=None) if utc else None

    def process_result_value(
        self, value: datetime | None, dialect: Any
    ) -> datetime | None:
        """Say that it's UTC."""
        return value.replace(tzinfo=UTC) if value else None

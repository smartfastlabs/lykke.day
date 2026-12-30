from typing import Any

from sqlalchemy.sql import Select

from lykke.domain import value_objects
from lykke.domain.entities import CalendarEntity
from lykke.domain.value_objects.task import EventCategory
from lykke.infrastructure.database.tables import calendars_tbl
from lykke.infrastructure.repositories.base.utils import (
    ensure_datetimes_utc,
    filter_init_false_fields,
)

from .base import UserScopedBaseRepository


CalendarQuery = value_objects.CalendarQuery


class CalendarRepository(UserScopedBaseRepository[CalendarEntity, CalendarQuery]):
    """User-scoped calendar repository."""

    Object = CalendarEntity
    table = calendars_tbl
    QueryClass = CalendarQuery

    def build_query(self, query: CalendarQuery) -> Select[tuple]:
        """Build a SQLAlchemy Core select statement from a query object."""
        stmt = super().build_query(query)

        if query.platform_id is not None:
            stmt = stmt.where(self.table.c.platform_id == query.platform_id)

        return stmt

    @staticmethod
    def entity_to_row(calendar: CalendarEntity) -> dict[str, Any]:
        """Convert a Calendar entity to a database row dict."""
        row: dict[str, Any] = {
            "id": calendar.id,
            "user_id": calendar.user_id,
            "name": calendar.name,
            "auth_token_id": calendar.auth_token_id,
            "platform_id": calendar.platform_id,
            "platform": calendar.platform,
            "default_event_category": (
                calendar.default_event_category.value
                if calendar.default_event_category
                else None
            ),
            "sync_enabled": calendar.sync_enabled,
            "sync_token": calendar.sync_token,
            "last_sync_at": calendar.last_sync_at,
            "last_full_sync_at": calendar.last_full_sync_at,
            "next_sync_at": calendar.next_sync_at,
            "sync_error": calendar.sync_error.value if calendar.sync_error else None,
            "sync_failures": calendar.sync_failures,
        }

        return row

    @classmethod
    def row_to_entity(cls, row: dict[str, Any]) -> CalendarEntity:
        """Convert a database row dict to a Calendar entity."""
        data = filter_init_false_fields(dict(row), CalendarEntity)

        sync_error = data.get("sync_error")
        if isinstance(sync_error, str):
            data["sync_error"] = value_objects.CalendarSyncError(sync_error)

        default_category = data.get("default_event_category")
        if isinstance(default_category, str):
            data["default_event_category"] = EventCategory(default_category)

        data = ensure_datetimes_utc(data, keys=("last_sync_at", "last_full_sync_at", "next_sync_at"))
        return CalendarEntity(**data)

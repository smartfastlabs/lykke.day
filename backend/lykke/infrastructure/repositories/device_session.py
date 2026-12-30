from typing import Any

from sqlalchemy import update

from lykke.domain.entities import DeviceSessionEntity
from lykke.domain.value_objects import DeviceSessionQuery
from lykke.infrastructure.database.tables import device_sessions_tbl

from .base import UserScopedBaseRepository


class DeviceSessionRepository(
    UserScopedBaseRepository[DeviceSessionEntity, DeviceSessionQuery]
):
    Object = DeviceSessionEntity
    table = device_sessions_tbl
    QueryClass = DeviceSessionQuery

    async def put(self, obj: DeviceSessionEntity) -> DeviceSessionEntity:
        """Update a session, without ever bringing back one that was removed.

        The base class would insert a missing row, which could sign a device back in if it
        was removed while one of its requests was still running.
        """
        row = self.entity_to_row(obj)
        stmt = update(self.table).where(self.table.c.id == obj.id).values(**row)
        async with self._get_connection(for_write=True) as conn:
            await conn.execute(self._apply_user_scope_to_mutate(stmt))
        return obj

    @staticmethod
    def entity_to_row(device_session: DeviceSessionEntity) -> dict[str, Any]:
        """Convert a DeviceSession entity to a database row dict."""
        return {
            "id": device_session.id,
            "user_id": device_session.user_id,
            "token_hash": device_session.token_hash,
            "name": device_session.name,
            "created_at": device_session.created_at,
            "last_seen_at": device_session.last_seen_at,
        }

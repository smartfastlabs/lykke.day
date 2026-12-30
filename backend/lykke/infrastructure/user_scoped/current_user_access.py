"""User-scoped access for the authenticated *current user* record.

This replaces using a global/unscoped UserRepository for normal application code.
"""

from __future__ import annotations

from datetime import UTC, datetime

from sqlalchemy import update

from lykke.application.identity import CurrentUserAccessProtocol
from lykke.core.exceptions import AuthorizationError
from lykke.core.utils.serialization import dataclass_to_json_dict
from lykke.domain.entities import UserEntity
from lykke.infrastructure.database.tables import users_tbl
from lykke.infrastructure.database.transaction import TransactionManager
from lykke.infrastructure.database.utils import get_engine


class CurrentUserAccess(CurrentUserAccessProtocol):
    def __init__(self, *, user: UserEntity) -> None:
        self._user_id = user.id

    async def update_user(self, updated: UserEntity) -> UserEntity:
        if updated.id != self._user_id:
            raise AuthorizationError("Cannot update another user")

        engine = get_engine()
        updated_at = updated.updated_at or datetime.now(UTC)

        async with engine.begin() as conn:
            await conn.execute(
                update(users_tbl)
                .where(users_tbl.c.id == self._user_id)
                .values(
                    name=updated.name,
                    settings=dataclass_to_json_dict(updated.settings),
                    updated_at=updated_at,
                )
            )

        # Ensure the returned entity carries the timestamp we persisted
        if updated.updated_at is None:
            updated = updated.clone(updated_at=updated_at)
        return updated

    async def update_password(self, hashed_password: str) -> None:
        async with TransactionManager() as conn:
            await conn.execute(
                update(users_tbl)
                .where(users_tbl.c.id == self._user_id)
                .values(hashed_password=hashed_password)
            )


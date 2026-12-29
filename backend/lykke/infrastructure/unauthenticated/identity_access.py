"""Explicit SQLAlchemy-based identity access for unauthenticated flows.

This module is the only place where cross-user identity lookups are allowed.
It intentionally exposes *only* specific methods (no generic repository surface).
"""

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from uuid import UUID

from sqlalchemy import insert, select

from lykke.application.identity import UnauthenticatedIdentityAccessProtocol
from lykke.core.utils.serialization import dataclass_to_json_dict
from lykke.domain import value_objects
from lykke.domain.entities import UserEntity
from lykke.infrastructure.database.tables import users_tbl
from lykke.infrastructure.database.utils import get_engine
from lykke.infrastructure.repositories.base.utils import ensure_datetimes_utc


def _coerce_user_settings(raw: Any) -> value_objects.UserSetting:
    if raw is None:
        return value_objects.UserSetting()
    if isinstance(raw, dict):
        return value_objects.UserSetting.from_dict(raw)
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except Exception:
            data = None
        return value_objects.UserSetting.from_dict(data if isinstance(data, dict) else None)
    # Unknown type; default defensively
    return value_objects.UserSetting()


def _user_row_to_entity(row: dict[str, Any]) -> UserEntity:
    settings = _coerce_user_settings(row.get("settings"))
    data: dict[str, Any] = {
        "id": row["id"],
        "name": row.get("name"),
        "phone_number": row.get("phone_number"),
        "settings": settings,
        "created_at": row.get("created_at") or datetime.now(UTC),
        "updated_at": row.get("updated_at"),
    }
    data = ensure_datetimes_utc(data, keys=("created_at", "updated_at"))
    return UserEntity(**data)


def _user_entity_to_row(user: UserEntity) -> dict[str, Any]:
    return {
        "id": user.id,
        "name": user.name,
        "phone_number": user.phone_number,
        "settings": dataclass_to_json_dict(user.settings),
        "created_at": user.created_at or datetime.now(UTC),
        "updated_at": user.updated_at,
    }


class UnauthenticatedIdentityAccess(UnauthenticatedIdentityAccessProtocol):
    """SQLAlchemy Core/ORM implementation of UnauthenticatedIdentityAccessProtocol."""

    async def list_all_users(self) -> list[UserEntity]:
        """List users background jobs should run for.

        That is the owner alone: rows left over from the hosted version have no
        password, and shouldn't cost any syncing or model calls.
        """
        engine = get_engine()
        async with engine.connect() as conn:
            result = await conn.execute(
                select(users_tbl)
                .where(users_tbl.c.hashed_password.is_not(None))
                .order_by(users_tbl.c.id)
            )
            rows = result.mappings().all()
            return [_user_row_to_entity(dict(row)) for row in rows]

    async def get_user_by_id(self, user_id: UUID) -> UserEntity | None:
        engine = get_engine()
        async with engine.connect() as conn:
            result = await conn.execute(select(users_tbl).where(users_tbl.c.id == user_id))
            row = result.mappings().first()
            return _user_row_to_entity(dict(row)) if row is not None else None

    async def get_user_by_phone_number(self, phone_number: str) -> UserEntity | None:
        engine = get_engine()
        async with engine.connect() as conn:
            result = await conn.execute(
                select(users_tbl).where(users_tbl.c.phone_number == phone_number)
            )
            row = result.mappings().first()
            return _user_row_to_entity(dict(row)) if row is not None else None

    async def create_user(self, user: UserEntity) -> UserEntity:
        engine = get_engine()
        row = _user_entity_to_row(user)
        async with engine.begin() as conn:
            await conn.execute(insert(users_tbl).values(**row))
        return user

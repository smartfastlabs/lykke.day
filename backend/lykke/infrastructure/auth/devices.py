"""Signed-in devices. Only a hash of each device's token is ever stored."""

from __future__ import annotations

import hashlib
import secrets
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import TYPE_CHECKING, Any
from uuid import UUID, uuid4

from sqlalchemy import delete, insert, select, update

from lykke.infrastructure.database.tables import device_sessions_tbl
from lykke.infrastructure.database.utils import get_engine
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess

if TYPE_CHECKING:
    from lykke.domain.entities import UserEntity

COOKIE_NAME = "lykke_auth"
COOKIE_MAX_AGE_SECONDS = 400 * 24 * 3600  # the longest browsers allow
IDLE_LIFETIME = timedelta(days=90)
_TOUCH_INTERVAL = timedelta(hours=1)


@dataclass(frozen=True, kw_only=True)
class Device:
    """A signed-in device, as shown by ``lykke devices``."""

    id: UUID
    name: str
    created_at: datetime
    last_seen_at: datetime


@dataclass(frozen=True, kw_only=True)
class AuthenticatedDevice:
    """The device making the current request, and the owner it belongs to."""

    session_id: UUID
    user: UserEntity


def _hash_token(token: str) -> str:
    # Tokens carry 256 random bits, so a fast unsalted hash is enough.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


async def create_device_session(*, user_id: UUID, name: str) -> str:
    """Sign a device in and return its token. The token can't be recovered later."""
    token = secrets.token_urlsafe(32)
    now = datetime.now(UTC)
    async with get_engine().begin() as conn:
        await conn.execute(
            insert(device_sessions_tbl).values(
                id=uuid4(),
                user_id=user_id,
                token_hash=_hash_token(token),
                name=name,
                created_at=now,
                last_seen_at=now,
            )
        )
    return token


async def authenticate_token(token: str) -> AuthenticatedDevice | None:
    """Resolve a cookie token to its device, or None if it is no longer valid."""
    now = datetime.now(UTC)
    async with get_engine().connect() as conn:
        row = (
            (
                await conn.execute(
                    select(device_sessions_tbl).where(
                        device_sessions_tbl.c.token_hash == _hash_token(token),
                        device_sessions_tbl.c.last_seen_at > now - IDLE_LIFETIME,
                    )
                )
            )
            .mappings()
            .first()
        )
    if row is None:
        return None

    user = await UnauthenticatedIdentityAccess().get_user_by_id(row["user_id"])
    if user is None:
        return None

    if row["last_seen_at"] < now - _TOUCH_INTERVAL:
        async with get_engine().begin() as conn:
            await conn.execute(
                update(device_sessions_tbl)
                .where(device_sessions_tbl.c.id == row["id"])
                .values(last_seen_at=now)
            )
    return AuthenticatedDevice(session_id=row["id"], user=user)


async def device_session_exists(session_id: UUID) -> bool:
    async with get_engine().connect() as conn:
        result = await conn.execute(
            select(device_sessions_tbl.c.id).where(
                device_sessions_tbl.c.id == session_id
            )
        )
        return result.first() is not None


async def list_devices() -> list[Device]:
    async with get_engine().connect() as conn:
        result = await conn.execute(
            select(device_sessions_tbl).order_by(
                device_sessions_tbl.c.last_seen_at.desc()
            )
        )
        rows: list[Any] = list(result.mappings().all())
    return [
        Device(
            id=row["id"],
            name=row["name"],
            created_at=row["created_at"],
            last_seen_at=row["last_seen_at"],
        )
        for row in rows
    ]


async def remove_device(session_id: UUID) -> bool:
    """Sign one device out. Returns False if it was already gone."""
    async with get_engine().begin() as conn:
        result = await conn.execute(
            delete(device_sessions_tbl)
            .where(device_sessions_tbl.c.id == session_id)
            .returning(device_sessions_tbl.c.id)
        )
        return result.first() is not None


async def remove_all_devices() -> int:
    """Sign every device out and return how many there were."""
    async with get_engine().begin() as conn:
        result = await conn.execute(
            delete(device_sessions_tbl).returning(device_sessions_tbl.c.id)
        )
        return len(result.all())

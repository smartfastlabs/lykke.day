"""The install's owner: the one user row that has a password.

Nothing here is reachable over HTTP except `verify_owner_password`. Creating the
owner and changing the password happen on the machine, through the `lykke` CLI.
"""

from __future__ import annotations

import asyncio
from dataclasses import dataclass
from typing import TYPE_CHECKING

from sqlalchemy import delete, select, update

from lykke.domain.entities import DayTemplateEntity, UserEntity
from lykke.infrastructure.database.tables import device_sessions_tbl, users_tbl
from lykke.infrastructure.database.utils import get_engine
from lykke.infrastructure.repositories import DayTemplateRepository
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess

from .passwords import generate_password, hash_password, verify_password

if TYPE_CHECKING:
    from datetime import datetime
    from uuid import UUID

_DEFAULT_TEMPLATE_SLUGS = ("default", "workday", "weekday", "weekend")

# Checked when there is no owner yet, so that case takes as long as a wrong password.
_UNUSABLE_HASH = hash_password(generate_password())


class NotSetUpError(Exception):
    """There is no owner yet."""


class AlreadySetUpError(Exception):
    """There is already an owner."""


@dataclass(frozen=True, kw_only=True)
class OwnerCandidate:
    """An existing user that could become the owner."""

    id: UUID
    name: str | None
    created_at: datetime
    is_owner: bool


async def list_owner_candidates() -> list[OwnerCandidate]:
    async with get_engine().connect() as conn:
        rows = (
            (await conn.execute(select(users_tbl).order_by(users_tbl.c.created_at)))
            .mappings()
            .all()
        )
    return [
        OwnerCandidate(
            id=row["id"],
            name=row["name"],
            created_at=row["created_at"],
            is_owner=row["hashed_password"] is not None,
        )
        for row in rows
    ]


async def verify_owner_password(password: str) -> UUID | None:
    """Return the owner's ID if the password is right."""
    async with get_engine().connect() as conn:
        row = (
            await conn.execute(
                select(users_tbl.c.id, users_tbl.c.hashed_password).where(
                    users_tbl.c.hashed_password.is_not(None)
                )
            )
        ).first()
    hashed = row.hashed_password if row else _UNUSABLE_HASH
    matches = await asyncio.to_thread(verify_password, password, hashed)
    return row.id if row and matches else None


async def set_up_owner(*, name: str | None, adopt_user_id: UUID | None = None) -> str:
    """Create the owner, or adopt an existing user, and return the new password."""
    candidates = await list_owner_candidates()
    if any(candidate.is_owner for candidate in candidates):
        raise AlreadySetUpError

    if adopt_user_id is None:
        user = UserEntity(name=name)
        await UnauthenticatedIdentityAccess().create_user(user)
        await DayTemplateRepository(user=user).insert_many(
            *(
                DayTemplateEntity(user_id=user.id, slug=slug, icon=None)
                for slug in _DEFAULT_TEMPLATE_SLUGS
            )
        )
        user_id = user.id
    else:
        user_id = adopt_user_id
        async with get_engine().begin() as conn:
            await conn.execute(
                update(users_tbl).where(users_tbl.c.id == user_id).values(name=name)
            )
    return await _replace_password(user_id)


async def reset_owner_password() -> str:
    """Replace the password, sign out every device and return the new password."""
    owner = next((c for c in await list_owner_candidates() if c.is_owner), None)
    if owner is None:
        raise NotSetUpError
    return await _replace_password(owner.id)


async def _replace_password(user_id: UUID) -> str:
    password = generate_password()
    async with get_engine().begin() as conn:
        await conn.execute(
            update(users_tbl)
            .where(users_tbl.c.id == user_id)
            .values(hashed_password=hash_password(password))
        )
        await conn.execute(delete(device_sessions_tbl))
    return password

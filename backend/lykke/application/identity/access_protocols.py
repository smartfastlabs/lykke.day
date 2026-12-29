"""Protocols for explicit identity access (unauthenticated + current-user).

These protocols intentionally expose *only* the minimal methods needed for:
- unauthenticated/login/user-creation flows (cross-user lookups allowed)
- authenticated user self-management (current-user only)

They replace unscoped repositories like UserRepository.
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from lykke.domain.entities import UserEntity


class UnauthenticatedIdentityAccessProtocol(Protocol):
    """Cross-user identity access for unauthenticated / integration flows."""

    async def list_all_users(self) -> list[UserEntity]:
        ...

    async def get_user_by_id(self, user_id: UUID) -> UserEntity | None:
        ...

    async def get_user_by_phone_number(self, phone_number: str) -> UserEntity | None:
        ...

    async def create_user(self, user: UserEntity) -> UserEntity:
        ...


class CurrentUserAccessProtocol(Protocol):
    """Authenticated user self-access (current user only)."""

    async def update_user(self, updated: UserEntity) -> UserEntity:
        ...


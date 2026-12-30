"""Protocols for explicit identity access (unauthenticated + current-user).

These protocols intentionally expose *only* the minimal methods needed for:
- unauthenticated/login/user-creation flows (cross-user lookups allowed)
- authenticated user self-management (current-user only)

They replace unscoped repositories like UserRepository.
"""

from __future__ import annotations

from typing import Protocol
from uuid import UUID

from lykke.domain.entities import DeviceSessionEntity, UserEntity
from lykke.domain.value_objects import UserCredentials


class UnauthenticatedIdentityAccessProtocol(Protocol):
    """Cross-user identity access for unauthenticated / integration flows."""

    async def list_all_users(self) -> list[UserEntity]:
        """List everybody, including users left over from the hosted version."""
        ...

    async def list_active_users(self) -> list[UserEntity]:
        """List who background jobs should run for: the owner, once there is one."""
        ...

    async def get_user_by_id(self, user_id: UUID) -> UserEntity | None:
        ...

    async def create_user(self, user: UserEntity) -> UserEntity:
        ...

    async def get_owner_credentials(self) -> UserCredentials | None:
        """Get the credentials of the one user who has a password."""
        ...

    async def save_owner(self, user: UserEntity, *, hashed_password: str) -> None:
        """Save a user's name and password, which makes them the owner."""
        ...

    async def get_device_session_by_token_hash(
        self, token_hash: str
    ) -> DeviceSessionEntity | None:
        ...


class CurrentUserAccessProtocol(Protocol):
    """Authenticated user self-access (current user only)."""

    async def update_user(self, updated: UserEntity) -> UserEntity:
        ...

    async def update_password(self, hashed_password: str) -> None:
        """Replace the password, as part of the current transaction if there is one."""
        ...


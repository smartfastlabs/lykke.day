"""Command to sign a device in with the owner's password."""

import asyncio
from dataclasses import dataclass, field
from functools import lru_cache

from lykke.application.commands.base import Command, CommandHandler
from lykke.application.identity import UnauthenticatedIdentityAccessProtocol
from lykke.application.unit_of_work import UnitOfWorkFactory
from lykke.core.exceptions import AuthenticationError
from lykke.core.utils.device_tokens import generate_device_token, hash_device_token
from lykke.core.utils.passwords import (
    generate_password,
    hash_password,
    verify_password,
)
from lykke.domain.entities import DeviceSessionEntity
from lykke.domain.value_objects import UserCredentials


@dataclass(frozen=True)
class LogInCommand(Command):
    """Command to sign a device in."""

    password: str = field(repr=False)
    device_name: str


@lru_cache(maxsize=1)
def _unusable_hash() -> str:
    """Checked when there is no owner, so that takes as long as a wrong password."""
    return hash_password(generate_password())


def _password_matches(password: str, owner: UserCredentials | None) -> bool:
    """Check the password. Slow on purpose (bcrypt), so run it in a thread."""
    hashed_password = owner.hashed_password if owner else _unusable_hash()
    return verify_password(password, hashed_password)


class LogInHandler(CommandHandler[LogInCommand, str]):
    """Checks the password and returns a token for the device to keep.

    Nobody is signed in yet, so this can't be a user-scoped handler.
    """

    def __init__(
        self,
        *,
        identity_access: UnauthenticatedIdentityAccessProtocol,
        uow_factory: UnitOfWorkFactory,
    ) -> None:
        self._identity_access = identity_access
        self._uow_factory = uow_factory

    async def handle(self, command: LogInCommand) -> str:
        """Sign the device in, or raise AuthenticationError."""
        owner = await self._identity_access.get_owner_credentials()
        matches = await asyncio.to_thread(_password_matches, command.password, owner)
        user = (
            await self._identity_access.get_user_by_id(owner.user_id)
            if owner and matches
            else None
        )
        if user is None:
            raise AuthenticationError("Wrong password")

        token = generate_device_token()
        async with self._uow_factory.create(user) as uow:
            await uow.create(
                DeviceSessionEntity(
                    user_id=user.id,
                    token_hash=hash_device_token(token),
                    name=command.device_name,
                )
            )
        return token

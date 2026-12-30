"""Command to sign a device in with the password."""

import asyncio
from dataclasses import dataclass, field
from functools import lru_cache

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import CredentialsRepositoryReadOnlyProtocol
from lykke.core.exceptions import AuthenticationError
from lykke.core.utils.device_tokens import generate_device_token, hash_device_token
from lykke.core.utils.passwords import (
    generate_password,
    hash_password,
    verify_password,
)
from lykke.domain.entities import DeviceSessionEntity
from lykke.domain.value_objects import Credentials


@dataclass(frozen=True)
class LogInCommand(Command):
    """Command to sign a device in."""

    password: str = field(repr=False)
    device_name: str


@lru_cache(maxsize=1)
def _unusable_hash() -> str:
    """Checked before setup, so that takes as long as a wrong password."""
    return hash_password(generate_password())


def _password_matches(password: str, credentials: Credentials | None) -> bool:
    """Check the password. Slow on purpose (bcrypt), so run it in a thread."""
    hashed_password = credentials.hashed_password if credentials else _unusable_hash()
    return verify_password(password, hashed_password) and credentials is not None


class LogInHandler(BaseCommandHandler[LogInCommand, str]):
    """Checks the password and returns a token for the device to keep."""

    credentials_ro_repo: CredentialsRepositoryReadOnlyProtocol

    async def handle(self, command: LogInCommand) -> str:
        """Sign the device in, or raise AuthenticationError."""
        credentials = await self.credentials_ro_repo.get()
        if not await asyncio.to_thread(
            _password_matches, command.password, credentials
        ):
            raise AuthenticationError("Wrong password")

        token = generate_device_token()
        async with self.new_uow() as uow:
            await uow.create(
                DeviceSessionEntity(
                    token_hash=hash_device_token(token),
                    name=command.device_name,
                )
            )
        return token

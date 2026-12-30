"""Command to replace the password."""

import asyncio
from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import CredentialsStoreProtocol
from lykke.application.repositories import DeviceSessionRepositoryReadOnlyProtocol
from lykke.core.utils.passwords import generate_password, hash_password
from lykke.domain.value_objects import Credentials


@dataclass(frozen=True)
class ResetPasswordCommand(Command):
    """Command to replace the password with a new one."""


class ResetPasswordHandler(BaseCommandHandler[ResetPasswordCommand, str]):
    """Replaces the password and signs every device out."""

    credentials_store: CredentialsStoreProtocol
    device_session_ro_repo: DeviceSessionRepositoryReadOnlyProtocol

    async def handle(self, command: ResetPasswordCommand) -> str:
        """Reset the password, and return the new one."""
        password = generate_password()
        hashed_password = await asyncio.to_thread(hash_password, password)
        # First, so that the old password can't sign a device in again.
        self.credentials_store.save(Credentials(hashed_password=hashed_password))
        async with self.new_uow() as uow:
            for device_session in await self.device_session_ro_repo.all():
                await uow.delete(device_session)
        return password

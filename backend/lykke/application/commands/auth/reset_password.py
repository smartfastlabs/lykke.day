"""Command to replace the owner's password."""

import asyncio
from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.identity import CurrentUserAccessProtocol
from lykke.application.repositories import DeviceSessionRepositoryReadOnlyProtocol
from lykke.core.utils.passwords import generate_password, hash_password


@dataclass(frozen=True)
class ResetPasswordCommand(Command):
    """Command to replace the password with a new one."""


class ResetPasswordHandler(BaseCommandHandler[ResetPasswordCommand, str]):
    """Replaces the password and signs every device out."""

    current_user_access: CurrentUserAccessProtocol
    device_session_ro_repo: DeviceSessionRepositoryReadOnlyProtocol

    async def handle(self, command: ResetPasswordCommand) -> str:
        """Reset the password, and return the new one."""
        password = generate_password()
        hashed_password = await asyncio.to_thread(hash_password, password)
        async with self.new_uow() as uow:
            await self.current_user_access.update_password(hashed_password)
            for device_session in await self.device_session_ro_repo.all():
                await uow.delete(device_session)
        return password

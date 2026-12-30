"""Command to sign every device out."""

from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import LoginCodeStoreProtocol
from lykke.application.repositories import DeviceSessionRepositoryReadOnlyProtocol


@dataclass(frozen=True)
class RemoveAllDevicesCommand(Command):
    """Command to sign every device out."""


class RemoveAllDevicesHandler(BaseCommandHandler[RemoveAllDevicesCommand, None]):
    """Signs every device out, for when one is lost."""

    device_session_ro_repo: DeviceSessionRepositoryReadOnlyProtocol
    login_code_store: LoginCodeStoreProtocol

    async def handle(self, command: RemoveAllDevicesCommand) -> None:
        """Remove every device's session, and the code that could add one."""
        _ = command
        async with self.new_uow() as uow:
            for device_session in await self.device_session_ro_repo.all():
                await uow.delete(device_session)
        # Afterwards, so that none of them can have made another way back in.
        self.login_code_store.remove()

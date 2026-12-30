"""Command to sign a device out."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import LoginCodeStoreProtocol
from lykke.application.repositories import DeviceSessionRepositoryReadOnlyProtocol


@dataclass(frozen=True)
class RemoveDeviceCommand(Command):
    """Command to sign a device out."""

    device_session_id: UUID


class RemoveDeviceHandler(BaseCommandHandler[RemoveDeviceCommand, None]):
    """Signs a device out."""

    device_session_ro_repo: DeviceSessionRepositoryReadOnlyProtocol
    login_code_store: LoginCodeStoreProtocol

    async def handle(self, command: RemoveDeviceCommand) -> None:
        """Remove the device's session.

        Raises:
            NotFoundError: If the device isn't signed in
        """
        async with self.new_uow() as uow:
            device_session = await self.device_session_ro_repo.get(
                command.device_session_id
            )
            await uow.delete(device_session)
        # It may have been lost, and this could be a way back in that it made.
        self.login_code_store.remove()

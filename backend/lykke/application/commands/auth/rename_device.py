"""Command to change what a signed-in device is called."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import DeviceSessionRepositoryReadOnlyProtocol
from lykke.domain.entities import DeviceSessionEntity


@dataclass(frozen=True)
class RenameDeviceCommand(Command):
    """Command to change what a signed-in device is called."""

    device_session_id: UUID
    name: str


class RenameDeviceHandler(BaseCommandHandler[RenameDeviceCommand, DeviceSessionEntity]):
    """Changes what a signed-in device is called."""

    device_session_ro_repo: DeviceSessionRepositoryReadOnlyProtocol

    async def handle(self, command: RenameDeviceCommand) -> DeviceSessionEntity:
        """Rename the device.

        Raises:
            NotFoundError: If the device isn't signed in
        """
        async with self.new_uow() as uow:
            device_session = await self.device_session_ro_repo.get(
                command.device_session_id
            )
            return uow.add(device_session.rename(command.name))

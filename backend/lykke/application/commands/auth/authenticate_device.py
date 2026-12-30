"""Command to find out which device is making a request."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import DeviceSessionRepositoryReadOnlyProtocol
from lykke.core.exceptions import AuthenticationError
from lykke.core.utils.device_tokens import hash_device_token
from lykke.domain.entities import DeviceSessionEntity
from lykke.domain.value_objects import DeviceSessionQuery


@dataclass(frozen=True)
class AuthenticateDeviceCommand(Command):
    """Command to resolve a device's token. Also records that the device was used."""

    token: str = field(repr=False)


class AuthenticateDeviceHandler(
    BaseCommandHandler[AuthenticateDeviceCommand, DeviceSessionEntity]
):
    """Resolves a device's token to its session."""

    device_session_ro_repo: DeviceSessionRepositoryReadOnlyProtocol

    async def handle(self, command: AuthenticateDeviceCommand) -> DeviceSessionEntity:
        """Authenticate the device, or raise AuthenticationError."""
        now = datetime.now(UTC)
        device_session = await self.device_session_ro_repo.search_one_or_none(
            DeviceSessionQuery(token_hash=hash_device_token(command.token))
        )
        if device_session is None or device_session.is_expired(now):
            raise AuthenticationError("Not signed in")

        if device_session.needs_seen_update(now):
            async with self.new_uow() as uow:
                uow.add(device_session.mark_seen(now))
        return device_session

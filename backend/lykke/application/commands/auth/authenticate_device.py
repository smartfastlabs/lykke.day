"""Command to find out which device is making a request."""

from dataclasses import dataclass, field
from datetime import UTC, datetime
from uuid import UUID

from lykke.application.commands.base import Command, CommandHandler
from lykke.application.identity import UnauthenticatedIdentityAccessProtocol
from lykke.application.unit_of_work import UnitOfWorkFactory
from lykke.core.exceptions import AuthenticationError
from lykke.core.utils.device_tokens import hash_device_token
from lykke.domain.entities import UserEntity


@dataclass(frozen=True)
class AuthenticateDeviceCommand(Command):
    """Command to resolve a device's token. Also records that the device was used."""

    token: str = field(repr=False)


@dataclass(frozen=True)
class AuthenticatedDevice:
    """The device making the current request, and the owner it belongs to."""

    session_id: UUID
    user: UserEntity


class AuthenticateDeviceHandler(
    CommandHandler[AuthenticateDeviceCommand, AuthenticatedDevice]
):
    """Resolves a device's token to the device and its user.

    The token is what says who the user is, so this can't be a user-scoped handler.
    """

    def __init__(
        self,
        *,
        identity_access: UnauthenticatedIdentityAccessProtocol,
        uow_factory: UnitOfWorkFactory,
    ) -> None:
        self._identity_access = identity_access
        self._uow_factory = uow_factory

    async def handle(self, command: AuthenticateDeviceCommand) -> AuthenticatedDevice:
        """Authenticate the device, or raise AuthenticationError."""
        now = datetime.now(UTC)
        device_session = await self._identity_access.get_device_session_by_token_hash(
            hash_device_token(command.token)
        )
        if device_session is None or device_session.is_expired(now):
            raise AuthenticationError("Not signed in")
        user = await self._identity_access.get_user_by_id(device_session.user_id)
        if user is None:
            raise AuthenticationError("Not signed in")

        if device_session.needs_seen_update(now):
            async with self._uow_factory.create(user) as uow:
                uow.add(device_session.mark_seen(now))
        return AuthenticatedDevice(session_id=device_session.id, user=user)

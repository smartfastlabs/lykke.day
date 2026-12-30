"""Command to sign a device in with a one-time code."""

from dataclasses import dataclass, field
from datetime import UTC, datetime

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import LoginCodeStoreProtocol
from lykke.core.exceptions import AuthenticationError
from lykke.core.utils.device_tokens import generate_device_token, hash_device_token
from lykke.domain.entities import DeviceSessionEntity


@dataclass(frozen=True)
class LogInCommand(Command):
    """Command to sign a device in."""

    code: str = field(repr=False)
    device_name: str


class LogInHandler(BaseCommandHandler[LogInCommand, str]):
    """Checks the code and returns a token for the device to keep."""

    login_code_store: LoginCodeStoreProtocol

    async def handle(self, command: LogInCommand) -> str:
        """Sign the device in, or raise AuthenticationError."""
        login_code = self.login_code_store.get()
        if (
            login_code is None
            or not login_code.accepts(command.code, datetime.now(UTC))
            # Before signing in, so that two devices can't use the same code.
            or not self.login_code_store.remove()
        ):
            # Doesn't say which it was, or a guess would tell whether there is a code.
            raise AuthenticationError(
                "That code doesn't work. A code can be used once, for 10 minutes."
            )

        token = generate_device_token()
        async with self.new_uow() as uow:
            await uow.create(
                DeviceSessionEntity(
                    token_hash=hash_device_token(token),
                    name=command.device_name,
                )
            )
        return token

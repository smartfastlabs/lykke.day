"""Command to get a code for signing in on a new device."""

from dataclasses import dataclass
from datetime import UTC, datetime

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import LoginCodeStoreProtocol
from lykke.core.utils.login_codes import generate_login_code
from lykke.domain.value_objects import LoginCode, NewLoginCode


@dataclass(frozen=True)
class CreateLoginCodeCommand(Command):
    """Command to get a code for signing in on a new device."""


class CreateLoginCodeHandler(BaseCommandHandler[CreateLoginCodeCommand, NewLoginCode]):
    """Makes a code that signs one device in. An earlier code stops working."""

    login_code_store: LoginCodeStoreProtocol

    async def handle(self, command: CreateLoginCodeCommand) -> NewLoginCode:
        """Make a code. Only its hash is kept, so it can't be shown again."""
        _ = command
        code = generate_login_code()
        login_code = LoginCode.create(code, datetime.now(UTC))
        self.login_code_store.save(login_code)
        return NewLoginCode(code=code, expires_at=login_code.expires_at)

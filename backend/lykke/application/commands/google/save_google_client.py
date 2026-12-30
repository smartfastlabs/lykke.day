"""Command to save the owner's own Google client."""

import json
from dataclasses import dataclass, field
from typing import Any

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.google_sign_in_protocol import (
    GoogleSignInGatewayProtocol,
)
from lykke.core.exceptions import BadRequestError


@dataclass(frozen=True)
class SaveGoogleClientCommand(Command):
    """Command to save the client file downloaded from Google."""

    content: str = field(repr=False)


class SaveGoogleClientHandler(BaseCommandHandler[SaveGoogleClientCommand, None]):
    """Checks that the file is a desktop app's client, and saves it."""

    google_sign_in_gateway: GoogleSignInGatewayProtocol

    async def handle(self, command: SaveGoogleClientCommand) -> None:
        """Save the client.

        Raises:
            BadRequestError: If it isn't the kind of file Lykke needs
        """
        try:
            config: Any = json.loads(command.content)
        except ValueError as error:
            raise BadRequestError("That isn't a JSON file.") from error

        if isinstance(config, dict) and "web" in config:
            raise BadRequestError(
                "This client was made for a web application. Create one with the "
                'application type "Desktop app" instead.'
            )
        client = config.get("installed") if isinstance(config, dict) else None
        if not isinstance(client, dict) or not all(
            isinstance(client.get(key), str) for key in ("client_id", "client_secret")
        ):
            raise BadRequestError("That isn't a Google client file.")

        self.google_sign_in_gateway.save_client(config)

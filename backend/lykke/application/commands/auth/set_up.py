"""Command to set up a new install."""

import asyncio
from dataclasses import dataclass, replace

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    CredentialsRepositoryReadOnlyProtocol,
    DayTemplateRepositoryReadOnlyProtocol,
    SettingsRepositoryReadOnlyProtocol,
)
from lykke.core.exceptions import BadRequestError
from lykke.core.utils.passwords import generate_password, hash_password
from lykke.domain.entities import DayTemplateEntity
from lykke.domain.value_objects import Credentials

_DEFAULT_TEMPLATE_SLUGS = ("default", "workday", "weekday", "weekend")


@dataclass(frozen=True)
class SetUpCommand(Command):
    """Command to set Lykke up."""

    name: str | None = None


class SetUpHandler(BaseCommandHandler[SetUpCommand, str]):
    """Sets Lykke up and returns the new password.

    Settings and day templates that are already there, such as imported ones, stay.
    """

    credentials_ro_repo: CredentialsRepositoryReadOnlyProtocol
    day_template_ro_repo: DayTemplateRepositoryReadOnlyProtocol
    settings_ro_repo: SettingsRepositoryReadOnlyProtocol

    async def handle(self, command: SetUpCommand) -> str:
        """Set Lykke up. The password isn't stored, so it can't be shown again."""
        password = generate_password()
        hashed_password = await asyncio.to_thread(hash_password, password)
        async with self.new_uow() as uow:
            if await self.credentials_ro_repo.get() is not None:
                raise BadRequestError("Lykke is already set up")

            await uow.save_credentials(Credentials(hashed_password=hashed_password))
            await uow.save_settings(
                replace(await self.settings_ro_repo.get(), name=command.name)
            )
            existing = {
                template.slug for template in await self.day_template_ro_repo.all()
            }
            for slug in _DEFAULT_TEMPLATE_SLUGS:
                if slug not in existing:
                    await uow.create(DayTemplateEntity(slug=slug))
        return password

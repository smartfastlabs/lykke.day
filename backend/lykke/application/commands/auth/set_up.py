"""Command to set up a new install."""

from dataclasses import dataclass, replace

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import UserSettingsStoreProtocol
from lykke.application.repositories import DayTemplateRepositoryReadOnlyProtocol
from lykke.domain.entities import DayTemplateEntity

_DEFAULT_TEMPLATE_SLUGS = ("default", "workday", "weekday", "weekend")


@dataclass(frozen=True)
class SetUpCommand(Command):
    """Command to set Lykke up."""

    name: str | None = None


class SetUpHandler(BaseCommandHandler[SetUpCommand, None]):
    """Adds what Lykke needs to start with.

    Settings and day templates that are already there stay, so doing it again is safe.
    """

    day_template_ro_repo: DayTemplateRepositoryReadOnlyProtocol
    user_settings_store: UserSettingsStoreProtocol

    async def handle(self, command: SetUpCommand) -> None:
        """Set Lykke up."""
        async with self.new_uow() as uow:
            existing = {
                template.slug for template in await self.day_template_ro_repo.all()
            }
            for slug in _DEFAULT_TEMPLATE_SLUGS:
                if slug not in existing:
                    await uow.create(DayTemplateEntity(slug=slug))
        # Last, because this is what makes it set up. Until then, it can be tried again.
        user_settings = self.user_settings_store.get()
        self.user_settings_store.save(
            replace(user_settings, name=command.name or user_settings.name)
        )

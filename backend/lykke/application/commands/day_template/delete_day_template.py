"""Command to delete a day template."""

import calendar
from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import UserSettingsStoreProtocol
from lykke.application.repositories import DayTemplateRepositoryReadOnlyProtocol
from lykke.core.exceptions import BadRequestError


@dataclass(frozen=True)
class DeleteDayTemplateCommand(Command):
    """Command to delete a day template."""

    day_template_id: UUID


class DeleteDayTemplateHandler(BaseCommandHandler[DeleteDayTemplateCommand, None]):
    """Deletes a day template."""

    day_template_ro_repo: DayTemplateRepositoryReadOnlyProtocol
    user_settings_store: UserSettingsStoreProtocol

    async def handle(self, command: DeleteDayTemplateCommand) -> None:
        """Delete a day template.

        Args:
            command: The command containing the day template ID to delete

        Raises:
            NotFoundError: If day template not found
            BadRequestError: If a weekday is planned from it
        """
        async with self.new_uow() as uow:
            day_template = await self.day_template_ro_repo.get(command.day_template_id)
            used_on = [
                calendar.day_name[weekday]
                for weekday, slug in enumerate(self.user_settings_store.get().template_defaults)
                if slug == day_template.slug
            ]
            if used_on:
                # Without it, those days couldn't be planned at all.
                raise BadRequestError(
                    f"This template is used on {', '.join(used_on)}. "
                    "Choose another one in your profile first"
                )
            await uow.delete(day_template)

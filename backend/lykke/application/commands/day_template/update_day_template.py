"""Command to update an existing day template."""

from dataclasses import dataclass, replace
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import SettingsStoreProtocol
from lykke.application.repositories import DayTemplateRepositoryReadOnlyProtocol
from lykke.core.exceptions import BadRequestError
from lykke.domain.entities.day_template import DayTemplateEntity
from lykke.domain.events.day_template_events import DayTemplateUpdatedEvent
from lykke.domain.value_objects import DayTemplateQuery, DayTemplateUpdateObject


@dataclass(frozen=True)
class UpdateDayTemplateCommand(Command):
    """Command to update an existing day template."""

    day_template_id: UUID
    update_data: DayTemplateUpdateObject


class UpdateDayTemplateHandler(
    BaseCommandHandler[UpdateDayTemplateCommand, DayTemplateEntity]
):
    """Updates an existing day template."""

    day_template_ro_repo: DayTemplateRepositoryReadOnlyProtocol
    settings_store: SettingsStoreProtocol

    async def handle(self, command: UpdateDayTemplateCommand) -> DayTemplateEntity:
        """Update an existing day template.

        Args:
            command: The command containing the day template ID and update data

        Returns:
            The updated day template entity

        Raises:
            NotFoundError: If day template not found
            BadRequestError: If another template has the new name
        """
        async with self.new_uow() as uow:
            # Get the existing day template
            day_template = await self.day_template_ro_repo.get(command.day_template_id)
            old_slug = day_template.slug

            # Apply updates using domain method (adds EntityUpdatedEvent)
            day_template = day_template.apply_update(
                command.update_data, DayTemplateUpdatedEvent
            )

            if day_template.slug != old_slug and await self.day_template_ro_repo.search(
                DayTemplateQuery(slug=day_template.slug)
            ):
                raise BadRequestError(
                    f'There is already a template called "{day_template.slug}"'
                )

            # Add entity to UoW for saving
            uow.add(day_template)

        if day_template.slug != old_slug:
            self._rename_in_settings(old_slug, day_template.slug)
        return day_template

    def _rename_in_settings(self, old_slug: str, new_slug: str) -> None:
        """Keep planning the same weekdays from a template that has a new name."""
        settings = self.settings_store.get()
        self.settings_store.save(
            replace(
                settings,
                template_defaults=[
                    new_slug if slug == old_slug else slug
                    for slug in settings.template_defaults
                ],
            )
        )

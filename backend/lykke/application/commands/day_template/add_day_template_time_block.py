"""Command to add a time block to a day template."""

from dataclasses import dataclass
from datetime import time
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    DayTemplateRepositoryReadOnlyProtocol,
    TimeBlockDefinitionRepositoryReadOnlyProtocol,
)
from lykke.domain import value_objects
from lykke.domain.entities.day_template import DayTemplateEntity


@dataclass(frozen=True)
class AddDayTemplateTimeBlockCommand(Command):
    """Command to add a time block to a day template."""

    day_template_id: UUID
    time_block_definition_id: UUID
    start_time: time
    end_time: time


class AddDayTemplateTimeBlockHandler(
    BaseCommandHandler[AddDayTemplateTimeBlockCommand, DayTemplateEntity]
):
    """Add a time block to a day template."""

    day_template_ro_repo: DayTemplateRepositoryReadOnlyProtocol
    time_block_definition_ro_repo: TimeBlockDefinitionRepositoryReadOnlyProtocol

    async def handle(
        self, command: AddDayTemplateTimeBlockCommand
    ) -> DayTemplateEntity:
        """Add a time block to the day template, named after its definition.

        Args:
            command: The command containing the day template ID, the time block
                definition ID, and when the block starts and ends.

        Returns:
            The updated day template entity.
        """
        async with self.new_uow() as uow:
            definition = await self.time_block_definition_ro_repo.get(
                command.time_block_definition_id
            )
            day_template = await self.day_template_ro_repo.get(command.day_template_id)
            updated = day_template.add_time_block(
                value_objects.DayTemplateTimeBlock(
                    time_block_definition_id=definition.id,
                    start_time=command.start_time,
                    end_time=command.end_time,
                    name=definition.name,
                )
            )
            return uow.add(updated)

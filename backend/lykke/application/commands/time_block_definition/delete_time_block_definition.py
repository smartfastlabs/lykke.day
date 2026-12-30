"""Command to delete a time block definition."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    DayTemplateRepositoryReadOnlyProtocol,
    TimeBlockDefinitionRepositoryReadOnlyProtocol,
)
from lykke.core.exceptions import BadRequestError


@dataclass(frozen=True)
class DeleteTimeBlockDefinitionCommand(Command):
    """Command to delete a time block definition."""

    time_block_definition_id: UUID


class DeleteTimeBlockDefinitionHandler(
    BaseCommandHandler[DeleteTimeBlockDefinitionCommand, None]
):
    """Deletes a time block definition."""

    day_template_ro_repo: DayTemplateRepositoryReadOnlyProtocol
    time_block_definition_ro_repo: TimeBlockDefinitionRepositoryReadOnlyProtocol

    async def handle(self, command: DeleteTimeBlockDefinitionCommand) -> None:
        """Delete a time block definition.

        Args:
            command: The command containing the time block definition ID to delete.

        Raises:
            NotFoundError: If time block definition not found
            BadRequestError: If a day template uses it
        """
        async with self.new_uow() as uow:
            time_block_definition = await self.time_block_definition_ro_repo.get(
                command.time_block_definition_id
            )
            used_in = [
                template.slug
                for template in await self.day_template_ro_repo.all()
                if any(
                    block.time_block_definition_id == time_block_definition.id
                    for block in template.time_blocks
                )
            ]
            if used_in:
                # Without it, no day with that template could be planned.
                raise BadRequestError(
                    f"This time block is used in {', '.join(used_in)}. "
                    "Remove it there first"
                )
            await uow.delete(time_block_definition)

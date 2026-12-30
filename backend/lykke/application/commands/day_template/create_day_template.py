"""Command to create a new day template."""

from dataclasses import dataclass
from uuid import uuid7

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import DayTemplateRepositoryReadOnlyProtocol
from lykke.core.exceptions import BadRequestError
from lykke.domain.entities.day_template import DayTemplateEntity
from lykke.domain.value_objects import DayTemplateQuery


@dataclass(frozen=True)
class CreateDayTemplateCommand(Command):
    """Command to create a new day template."""

    day_template: DayTemplateEntity


class CreateDayTemplateHandler(
    BaseCommandHandler[CreateDayTemplateCommand, DayTemplateEntity]
):
    """Creates a new day template."""

    day_template_ro_repo: DayTemplateRepositoryReadOnlyProtocol

    async def handle(self, command: CreateDayTemplateCommand) -> DayTemplateEntity:
        """Create a new day template.

        Args:
            command: The command containing the day template entity to create

        Returns:
            The created day template entity

        Raises:
            BadRequestError: If another template has this name
        """
        slug = command.day_template.slug
        if await self.day_template_ro_repo.search(DayTemplateQuery(slug=slug)):
            raise BadRequestError(f'There is already a template called "{slug}"')
        # The ID that comes from the slug can belong to a template that was renamed since.
        day_template = command.day_template.clone(id=uuid7())
        async with self.new_uow() as uow:
            return await uow.create(day_template)

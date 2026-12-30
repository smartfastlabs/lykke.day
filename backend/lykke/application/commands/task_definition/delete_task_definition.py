"""Command to delete a task definition."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    RoutineDefinitionRepositoryReadOnlyProtocol,
    TaskDefinitionRepositoryReadOnlyProtocol,
)
from lykke.core.exceptions import BadRequestError


@dataclass(frozen=True)
class DeleteTaskDefinitionCommand(Command):
    """Command to delete a task definition."""

    task_definition_id: UUID


class DeleteTaskDefinitionHandler(
    BaseCommandHandler[DeleteTaskDefinitionCommand, None]
):
    """Deletes a task definition."""

    routine_definition_ro_repo: RoutineDefinitionRepositoryReadOnlyProtocol
    task_definition_ro_repo: TaskDefinitionRepositoryReadOnlyProtocol

    async def handle(self, command: DeleteTaskDefinitionCommand) -> None:
        """Delete a task definition.

        Args:
            command: The command containing the task definition ID to delete

        Raises:
            NotFoundError: If task definition not found
            BadRequestError: If a routine uses it
        """
        async with self.new_uow() as uow:
            task_definition = await self.task_definition_ro_repo.get(
                command.task_definition_id
            )
            used_in = [
                routine.name
                for routine in await self.routine_definition_ro_repo.all()
                if any(
                    task.task_definition_id == task_definition.id
                    for task in routine.tasks
                )
            ]
            if used_in:
                # Without it, no day with that routine could be planned.
                raise BadRequestError(
                    f"This task is used in {', '.join(used_in)}. Remove it there first"
                )
            await uow.delete(task_definition)

"""Command to record an action on all tasks in a routine for today."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    DayRepositoryReadOnlyProtocol,
    RoutineRepositoryReadOnlyProtocol,
    TaskRepositoryReadOnlyProtocol,
)
from lykke.domain import value_objects
from lykke.domain.entities import DayEntity, TaskEntity
from lykke.domain.services.timing_status import TimingStatusService


@dataclass(frozen=True)
class RecordRoutineActionCommand(Command):
    """Command to record an action on all tasks in a routine."""

    routine_id: UUID
    action: value_objects.Action


class RecordRoutineActionHandler(
    BaseCommandHandler[RecordRoutineActionCommand, list[TaskEntity]]
):
    """Records an action on all tasks in a routine for today."""

    routine_ro_repo: RoutineRepositoryReadOnlyProtocol
    day_ro_repo: DayRepositoryReadOnlyProtocol
    task_ro_repo: TaskRepositoryReadOnlyProtocol

    async def handle(self, command: RecordRoutineActionCommand) -> list[TaskEntity]:
        """Record an action on all tasks in a routine for today.

        Args:
            command: The command containing the routine ID and action

        Returns:
            List of updated Task entities

        Raises:
            NotFoundError: If the routine or day is not found
        """
        async with self.new_uow() as uow:
            routine = await self.routine_ro_repo.get(command.routine_id)

            day_id = DayEntity.id_from_date(routine.date)
            day = await self.day_ro_repo.get(day_id)

            all_tasks = await self.task_ro_repo.search(
                value_objects.TaskQuery(
                    date=routine.date,
                    routine_definition_ids=[routine.routine_definition_id],
                )
            )

            day_clock = self.user_settings.day_clock
            now = day_clock.now()
            previous_status = TimingStatusService.routine_status(
                routine, all_tasks, now, day_clock=day_clock
            )

            # An action is about what's left to do, so what was punted or completed
            # stays that way.
            tasks = [
                task
                for task in all_tasks
                if task.status
                not in (
                    value_objects.TaskStatus.PUNT,
                    value_objects.TaskStatus.COMPLETE,
                )
            ]

            updated_tasks: list[TaskEntity] = []
            for task in tasks:
                updated_task = day.record_task_action(task, command.action)
                updated_tasks.append(updated_task)

            routine.change_timing_status(
                previous_status,
                TimingStatusService.routine_status(
                    routine, all_tasks, now, day_clock=day_clock
                ),
            )

            for entity in (day, *updated_tasks, routine):
                if entity.has_events():
                    uow.add(entity)

            return updated_tasks

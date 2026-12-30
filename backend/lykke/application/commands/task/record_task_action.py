"""Command to record an action on a task."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    DayRepositoryReadOnlyProtocol,
    RoutineRepositoryReadOnlyProtocol,
    TaskRepositoryReadOnlyProtocol,
)
from lykke.application.unit_of_work import UnitOfWorkProtocol
from lykke.domain import value_objects
from lykke.domain.entities import DayEntity, TaskEntity
from lykke.domain.services.timing_status import TimingStatusService


@dataclass(frozen=True)
class RecordTaskActionCommand(Command):
    """Command to record an action on a task."""

    task_id: UUID
    action: value_objects.Action


class RecordTaskActionHandler(BaseCommandHandler[RecordTaskActionCommand, TaskEntity]):
    """Records an action on a task."""

    task_ro_repo: TaskRepositoryReadOnlyProtocol
    day_ro_repo: DayRepositoryReadOnlyProtocol
    routine_ro_repo: RoutineRepositoryReadOnlyProtocol

    async def handle(self, command: RecordTaskActionCommand) -> TaskEntity:
        """Record an action on a task through the Day aggregate root.

        Args:
            command: The command containing the task ID and action to record

        Returns:
            The updated Task entity

        Raises:
            NotFoundError: If the task or day is not found
        """
        async with self.new_uow() as uow:
            # Get the task to find its scheduled_date
            task = await self.task_ro_repo.get(command.task_id)

            # Get the Day aggregate root using the task's scheduled_date
            day_id = DayEntity.id_from_date(task.scheduled_date)
            day = await self.day_ro_repo.get(day_id)

            # Use Day aggregate root method to record action
            # This ensures proper aggregate boundaries and domain event handling
            # The method mutates the task in place and returns the updated task
            # Audit logs are automatically created by the UOW for audited events
            updated_task = day.record_task_action(task, command.action)

            # Add Day for events; add Task only if it emitted domain events
            uow.add(day)
            if updated_task.has_events():
                uow.add(updated_task)
            if updated_task.routine_definition_id is not None:
                await self._update_routine(
                    uow, updated_task, updated_task.routine_definition_id
                )

            return updated_task

    async def _update_routine(
        self, uow: UnitOfWorkProtocol, updated_task: TaskEntity, definition_id: UUID
    ) -> None:
        """Pass a task's new status on to the routine that it's part of."""
        date = updated_task.scheduled_date
        routines = await self.routine_ro_repo.search(
            value_objects.RoutineQuery(
                date=date, routine_definition_ids=[definition_id]
            )
        )
        tasks = await self.task_ro_repo.search(
            value_objects.TaskQuery(date=date, routine_definition_ids=[definition_id])
        )
        updated_tasks = [
            updated_task if task.id == updated_task.id else task for task in tasks
        ]
        day_clock = self.user_settings.day_clock
        now = day_clock.now()
        for routine in routines:
            routine.change_timing_status(
                TimingStatusService.routine_status(
                    routine, tasks, now, day_clock=day_clock
                ),
                TimingStatusService.routine_status(
                    routine, updated_tasks, now, day_clock=day_clock
                ),
            )
            if routine.has_events():
                uow.add(routine)

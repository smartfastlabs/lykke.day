from __future__ import annotations

from dataclasses import dataclass, field, replace
from typing import TYPE_CHECKING
from uuid import UUID  # noqa: TC003

from lykke.core.exceptions import NotFoundError
from lykke.domain import value_objects
from lykke.domain.entities.base import BaseEntityObject
from lykke.domain.events.routine_definition import RoutineDefinitionUpdatedEvent
from lykke.domain.value_objects.update import (
    RoutineDefinitionTaskUpdateObject,
    RoutineDefinitionUpdateObject,
)

if TYPE_CHECKING:
    from lykke.domain.events.base import DomainEvent


@dataclass(kw_only=True)
class RoutineDefinitionEntity(BaseEntityObject):
    name: str

    category: value_objects.TaskCategory
    routine_definition_schedule: value_objects.RecurrenceSchedule
    description: str = ""
    time_window: value_objects.TimeWindow | None = None
    tasks: list[value_objects.RoutineDefinitionTask] = field(default_factory=list)

    def _copy_with_tasks(
        self, tasks: list[value_objects.RoutineDefinitionTask]
    ) -> RoutineDefinitionEntity:
        """Return a copy of this routine definition with updated tasks."""
        return RoutineDefinitionEntity(
            id=self.id,
            name=self.name,
            category=self.category,
            routine_definition_schedule=self.routine_definition_schedule,
            description=self.description,
            time_window=self.time_window,
            tasks=tasks,
        )

    def record_event(self, event: DomainEvent) -> None:
        """Record a domain event on this aggregate."""
        super()._add_event(event)

    def add_task(
        self, task: value_objects.RoutineDefinitionTask
    ) -> RoutineDefinitionEntity:
        """Attach a task to the routine definition."""
        updated = self._copy_with_tasks([*self.tasks, task])
        updated.record_event(
            RoutineDefinitionUpdatedEvent(
                update_object=RoutineDefinitionUpdateObject(tasks=updated.tasks),
            )
        )
        return updated

    def update_task(
        self,
        routine_definition_task_id: UUID,
        task_update: RoutineDefinitionTaskUpdateObject,
    ) -> RoutineDefinitionEntity:
        """Update an attached task by RoutineDefinitionTask.id."""
        if all(task.id != routine_definition_task_id for task in self.tasks):
            raise NotFoundError("Routine task not found")

        updated = self._copy_with_tasks(
            [
                (
                    replace(task, **task_update.changes())
                    if task.id == routine_definition_task_id
                    else task
                )
                for task in self.tasks
            ]
        )
        updated.record_event(
            RoutineDefinitionUpdatedEvent(
                update_object=RoutineDefinitionUpdateObject(tasks=updated.tasks),
            )
        )
        return updated

    def remove_task(self, routine_definition_task_id: UUID) -> RoutineDefinitionEntity:
        """Detach a task from the routine definition by RoutineDefinitionTask.id."""
        filtered_tasks = [
            task for task in self.tasks if task.id != routine_definition_task_id
        ]

        if len(filtered_tasks) == len(self.tasks):
            raise NotFoundError("Routine task not found")

        removed_task = next(
            (task for task in self.tasks if task.id == routine_definition_task_id),
            None,
        )
        if removed_task is None:
            raise NotFoundError("Routine task not found")
        updated = self._copy_with_tasks(filtered_tasks)
        updated.record_event(
            RoutineDefinitionUpdatedEvent(
                update_object=RoutineDefinitionUpdateObject(tasks=updated.tasks),
            )
        )
        return updated

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING

from lykke.domain import value_objects
from lykke.domain.entities.base import BaseEntityObject
from lykke.domain.entities.has_date import HasDateMixin
from lykke.domain.events.timing_status_events import RoutineTimingStatusChangedEvent

if TYPE_CHECKING:
    from datetime import date as dt_date, datetime
    from uuid import UUID

    from lykke.domain.entities.routine_definition import RoutineDefinitionEntity


@dataclass(kw_only=True)
class RoutineEntity(HasDateMixin, BaseEntityObject):
    date: dt_date
    routine_definition_id: UUID
    name: str
    category: value_objects.TaskCategory
    description: str = ""
    status: value_objects.TaskStatus = value_objects.TaskStatus.NOT_STARTED
    snoozed_until: datetime | None = None
    time_window: value_objects.TimeWindow | None = None

    def __post_init__(self) -> None:
        self.resolve_day_id()

    @classmethod
    def from_definition(
        cls,
        routine_definition: RoutineDefinitionEntity,
        date: dt_date,
    ) -> RoutineEntity:
        """Build a RoutineEntity from a RoutineDefinitionEntity for a given date."""
        return cls(
            date=date,
            routine_definition_id=routine_definition.id,
            name=routine_definition.name,
            category=routine_definition.category,
            description=routine_definition.description,
            time_window=routine_definition.time_window,
        )

    def change_timing_status(
        self,
        previous: value_objects.TimingStatusInfo,
        current: value_objects.TimingStatusInfo,
    ) -> None:
        """Tell open apps that this routine became due, hidden and so on.

        That follows from its tasks and the time, so there is nothing to save.
        """
        if current == previous:
            return
        self._add_event(
            RoutineTimingStatusChangedEvent(
                routine_id=self.id,
                old_timing_status=previous.status,
                new_timing_status=current.status,
                old_next_available_time=previous.next_available_time,
                new_next_available_time=current.next_available_time,
                routine_date=self.date,
                entity_id=self.id,
                entity_type="routine",
                entity_date=self.date,
            )
        )

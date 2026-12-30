"""What is left when a routine that has been on some days is deleted."""

from datetime import date
from uuid import uuid4

import pytest

from lykke.core.exceptions import NotFoundError
from lykke.domain.entities import RoutineDefinitionEntity, RoutineEntity
from lykke.domain.value_objects import (
    RecurrenceSchedule,
    RoutineQuery,
    TaskCategory,
    TaskFrequency,
)
from lykke.infrastructure.repositories import RoutineRepository


@pytest.mark.asyncio
async def test_days_keep_a_deleted_routine(routine_definition_repo) -> None:
    today = date(2026, 3, 10)
    definition = await routine_definition_repo.put(
        RoutineDefinitionEntity(
            id=uuid4(),
            name="Morning",
            category=TaskCategory.HOUSE,
            routine_definition_schedule=RecurrenceSchedule(
                frequency=TaskFrequency.DAILY
            ),
        )
    )
    await RoutineRepository().put(RoutineEntity.from_definition(definition, today))

    await routine_definition_repo.delete(definition)

    with pytest.raises(NotFoundError):
        await routine_definition_repo.get(definition.id)
    [routine] = await RoutineRepository().search(RoutineQuery(date=today))
    assert routine.name == "Morning"

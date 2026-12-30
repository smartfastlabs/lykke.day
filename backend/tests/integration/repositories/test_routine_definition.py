"""Integration tests for RoutineDefinitionRepository."""

from datetime import time
from uuid import uuid4

import pytest

from lykke.core.exceptions import NotFoundError
from lykke.domain.entities import RoutineDefinitionEntity
from lykke.domain.value_objects.routine_definition import (
    RecurrenceSchedule,
    RoutineDefinitionTask,
    TimeWindow,
)
from lykke.domain.value_objects.task import TaskCategory, TaskFrequency


@pytest.mark.asyncio
async def test_get(routine_definition_repo):
    """Test getting a routine by ID."""
    routine_definition = RoutineDefinitionEntity(
        id=uuid4(),
        name="Test Routine Definition",
        category=TaskCategory.HOUSE,
        description="Test description",
        routine_definition_schedule=RecurrenceSchedule(frequency=TaskFrequency.DAILY),
        tasks=[],
    )
    await routine_definition_repo.put(routine_definition)

    result = await routine_definition_repo.get(routine_definition.id)

    assert result.id == routine_definition.id
    assert result.name == "Test Routine Definition"


@pytest.mark.asyncio
async def test_get_not_found(routine_definition_repo):
    """Test getting a non-existent routine raises NotFoundError."""
    with pytest.raises(NotFoundError):
        await routine_definition_repo.get(uuid4())


@pytest.mark.asyncio
async def test_put(routine_definition_repo):
    """Test creating a new routine."""
    routine_definition = RoutineDefinitionEntity(
        id=uuid4(),
        name="New Routine Definition",
        category=TaskCategory.HOUSE,
        description="New description",
        routine_definition_schedule=RecurrenceSchedule(frequency=TaskFrequency.DAILY),
        tasks=[],
    )

    result = await routine_definition_repo.put(routine_definition)

    assert result.name == "New Routine Definition"
    assert result.category == TaskCategory.HOUSE


@pytest.mark.asyncio
async def test_all(routine_definition_repo):
    """Test getting all routines."""
    routine1 = RoutineDefinitionEntity(
        id=uuid4(),
        name="Routine Definition 1",
        category=TaskCategory.HOUSE,
        description="Description 1",
        routine_definition_schedule=RecurrenceSchedule(frequency=TaskFrequency.DAILY),
        tasks=[],
    )
    routine2 = RoutineDefinitionEntity(
        id=uuid4(),
        name="Routine Definition 2",
        category=TaskCategory.HOUSE,
        description="Description 2",
        routine_definition_schedule=RecurrenceSchedule(frequency=TaskFrequency.WEEKLY),
        tasks=[],
    )
    await routine_definition_repo.put(routine1)
    await routine_definition_repo.put(routine2)

    all_routine_definitions = await routine_definition_repo.all()

    routine_definition_ids = [r.id for r in all_routine_definitions]
    assert routine1.id in routine_definition_ids
    assert routine2.id in routine_definition_ids


@pytest.mark.asyncio
async def test_put_with_task_time_window(routine_definition_repo):
    """Ensure tasks with time windows are serialized/deserialized."""
    routine_definition = RoutineDefinitionEntity(
        id=uuid4(),
        name="With Task Schedule",
        category=TaskCategory.HOUSE,
        description="Has scheduled task",
        routine_definition_schedule=RecurrenceSchedule(frequency=TaskFrequency.DAILY),
        tasks=[
            RoutineDefinitionTask(
                task_definition_id=uuid4(),
                name="Test Task",
                time_window=TimeWindow(
                    start_time=time(hour=9, minute=0),
                    end_time=time(hour=10, minute=0),
                ),
            )
        ],
    )

    await routine_definition_repo.put(routine_definition)
    result = await routine_definition_repo.get(routine_definition.id)

    assert result.tasks
    first = result.tasks[0]
    assert first.time_window is not None
    assert first.time_window.start_time == time(hour=9, minute=0)
    assert first.time_window.end_time == time(hour=10, minute=0)

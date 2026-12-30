"""Integration tests for TaskDefinitionRepository."""

from uuid import uuid4

import pytest

from lykke.core.exceptions import NotFoundError
from lykke.domain.entities import TaskDefinitionEntity
from lykke.domain.value_objects.task import TaskType


@pytest.mark.asyncio
async def test_get(task_definition_repo):
    """Test getting a task definition by ID."""
    task_def = TaskDefinitionEntity(
        name="Test Task",
        description="Test description",
        type=TaskType.ACTIVITY,
    )
    await task_definition_repo.put(task_def)

    result = await task_definition_repo.get(task_def.id)

    assert result.id == task_def.id
    assert result.name == "Test Task"


@pytest.mark.asyncio
async def test_get_not_found(task_definition_repo):
    """Test getting a non-existent task definition raises NotFoundError."""
    with pytest.raises(NotFoundError):
        await task_definition_repo.get(uuid4())


@pytest.mark.asyncio
async def test_put(task_definition_repo):
    """Test creating a new task definition."""
    task_def = TaskDefinitionEntity(
        name="New Task",
        description="New description",
        type=TaskType.ACTIVITY,
    )

    result = await task_definition_repo.put(task_def)

    assert result.name == "New Task"
    assert result.type == TaskType.ACTIVITY


@pytest.mark.asyncio
async def test_all(task_definition_repo):
    """Test getting all task definitions."""
    task_def1 = TaskDefinitionEntity(
        name="Task 1",
        description="Description 1",
        type=TaskType.ACTIVITY,
    )
    task_def2 = TaskDefinitionEntity(
        name="Task 2",
        description="Description 2",
        type=TaskType.ACTIVITY,
    )
    await task_definition_repo.put(task_def1)
    await task_definition_repo.put(task_def2)

    all_defs = await task_definition_repo.all()

    def_ids = [d.id for d in all_defs]
    assert task_def1.id in def_ids
    assert task_def2.id in def_ids

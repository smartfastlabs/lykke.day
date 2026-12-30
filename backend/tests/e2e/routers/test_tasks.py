"""E2E tests for task routes."""

from datetime import time
from uuid import uuid4

import pytest
from fastapi import status

from lykke.core.utils.dates import DayClock, ensure_utc
from lykke.domain.entities import TaskEntity
from lykke.domain.value_objects import TaskQuery
from lykke.domain.value_objects.task import (
    TaskCategory,
    TaskFrequency,
    TaskStatus,
    TaskType,
)
from lykke.infrastructure.repositories import TaskRepository
from tests.e2e.conftest import schedule_day


@pytest.mark.asyncio
async def test_complete_task_action(authenticated_client, test_date):
    """Test completing a task via the API.

    This is a regression test for a bug where completing a task would fail with:
    ValueError: 'TaskStatus.NOT_STARTED' is not a valid TaskStatus

    The bug was caused by using str(enum) instead of enum.value when serializing
    to the database, which produced 'TaskStatus.NOT_STARTED' instead of 'NOT_STARTED'.
    """
    client = await authenticated_client()

    # Ensure day exists by scheduling it
    await schedule_day(test_date)

    # Create a test task
    task_repo = TaskRepository()
    test_task = TaskEntity(
        id=uuid4(),
        name="Test Task",
        status=TaskStatus.NOT_STARTED,
        type=TaskType.ACTIVITY,
        description="Test task for completion",
        category=TaskCategory.HOUSE,
        frequency=TaskFrequency.DAILY,
        scheduled_date=test_date,
    )
    await task_repo.put(test_task)

    # Verify task starts with NOT_STARTED status
    assert test_task.status == TaskStatus.NOT_STARTED

    # Complete the task via API
    response = client.post(
        f"/tasks/{test_task.id}/actions",
        json={"type": "COMPLETE"},
    )

    # Verify the response is successful
    assert response.status_code == status.HTTP_200_OK

    # Verify the task status changed to COMPLETE
    data = response.json()
    assert data["status"] == "COMPLETE"
    assert data["id"] == str(test_task.id)
    assert data["completed_at"] is not None


@pytest.mark.asyncio
async def test_punt_task_action(authenticated_client, test_date):
    """Test punting a task via the API."""
    client = await authenticated_client()

    # Ensure day exists by scheduling it
    await schedule_day(test_date)

    # Create a test task
    task_repo = TaskRepository()
    test_task = TaskEntity(
        id=uuid4(),
        name="Test Task to Punt",
        status=TaskStatus.NOT_STARTED,
        type=TaskType.ACTIVITY,
        description="Test task for punting",
        category=TaskCategory.HOUSE,
        frequency=TaskFrequency.DAILY,
        scheduled_date=test_date,
    )
    await task_repo.put(test_task)

    # Verify task starts with NOT_STARTED status
    assert test_task.status == TaskStatus.NOT_STARTED

    # Punt the task via API
    response = client.post(
        f"/tasks/{test_task.id}/actions",
        json={"type": "PUNT"},
    )

    # Verify the response is successful
    assert response.status_code == status.HTTP_200_OK

    # Verify the task status changed to PUNT
    data = response.json()
    assert data["status"] == "PUNT"
    assert data["id"] == str(test_task.id)


@pytest.mark.asyncio
async def test_snooze_task_action(authenticated_client, test_date):
    """Test snoozing a task via the API persists to DB."""
    client = await authenticated_client()

    # Ensure day exists by scheduling it
    await schedule_day(test_date)

    # Create a test task
    task_repo = TaskRepository()
    test_task = TaskEntity(
        id=uuid4(),
        name="Test Task to Snooze",
        status=TaskStatus.NOT_STARTED,
        type=TaskType.ACTIVITY,
        description="Test task for snoozing",
        category=TaskCategory.HOUSE,
        frequency=TaskFrequency.DAILY,
        scheduled_date=test_date,
    )
    await task_repo.put(test_task)

    snoozed_until = "2026-01-26T02:35:55.881Z"

    # Snooze the task via API
    response = client.post(
        f"/tasks/{test_task.id}/actions",
        json={"type": "SNOOZE", "data": {"snoozed_until": snoozed_until}},
    )

    # Verify the response is successful
    assert response.status_code == status.HTTP_200_OK

    data = response.json()
    assert data["status"] == "SNOOZE"
    assert data["id"] == str(test_task.id)
    assert data["snoozed_until"] is not None

    persisted_task = await task_repo.get(test_task.id)
    assert persisted_task.status == TaskStatus.SNOOZE
    assert persisted_task.snoozed_until == ensure_utc(snoozed_until)


@pytest.mark.asyncio
async def test_a_task_is_added_and_moved_to_another_day(authenticated_client):
    client = await authenticated_client()
    today, tomorrow = DayClock().today(), DayClock().tomorrow()
    await schedule_day(today)
    await schedule_day(tomorrow)

    added = client.post(
        "/tasks/adhoc",
        json={
            "scheduled_date": today.isoformat(),
            "name": "Pack lunch",
            "category": "HOUSE",
            "time_window": {"start_time": "08:00:00"},
        },
    )
    assert added.status_code == status.HTTP_201_CREATED
    [task] = await TaskRepository().search(TaskQuery(date=today))
    assert (task.name, task.type) == ("Pack lunch", TaskType.ADHOC)
    assert task.time_window.start_time == time(8)

    moved = client.post(
        f"/tasks/{task.id}/reschedule", json={"scheduled_date": tomorrow.isoformat()}
    )
    assert moved.status_code == status.HTTP_200_OK
    assert moved.json()["scheduled_date"] == tomorrow.isoformat()
    assert await TaskRepository().search(TaskQuery(date=today)) == []
    [task] = await TaskRepository().search(TaskQuery(date=tomorrow))
    assert task.name == "Pack lunch"

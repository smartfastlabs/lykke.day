"""E2E tests for the /me endpoints."""

from datetime import UTC, datetime
from uuid import UUID

import pytest

from lykke.core.utils.dates import DayClock
from lykke.domain import value_objects
from lykke.domain.entities.day import DayEntity
from lykke.infrastructure.repositories import (
    DayRepository,
    DayTemplateRepository,
    RoutineRepository,
    TaskRepository,
)


@pytest.mark.asyncio
async def test_update_day_basics_persists(authenticated_client):
    client = await authenticated_client()

    # Create today's day so reschedule can run
    today = DayClock().today()
    template_repo = DayTemplateRepository()
    template = await template_repo.search_one(
        value_objects.DayTemplateQuery(slug="default")
    )
    day_repo = DayRepository()
    await day_repo.put(DayEntity.create_for_date(today, template=template))

    # Ensure today's day exists
    reschedule_response = client.put("/days/today/reschedule")
    assert reschedule_response.status_code == 200
    reschedule_data = reschedule_response.json()
    day_id = reschedule_data["day"]["id"]

    payload = {
        "title": "Focus",
        "text": "Ship the high level plan",
        "intentions": ["Be present", "Stay focused"],
    }
    response = client.patch(
        f"/days/{day_id}",
        json={
            "high_level_plan": payload,
            "starts_at": "2026-03-10T10:00:00Z",
            "ends_at": "2026-03-11T06:00:00Z",
        },
    )

    assert response.status_code == 200
    data = response.json()
    assert data["high_level_plan"]["title"] == payload["title"]
    assert data["high_level_plan"]["text"] == payload["text"]
    assert data["high_level_plan"]["intentions"] == payload["intentions"]
    assert data["status"] == "STARTED"
    repo = DayRepository()
    updated_day = await repo.get(UUID(day_id))

    assert updated_day.high_level_plan is not None
    assert updated_day.high_level_plan.title == payload["title"]
    assert updated_day.high_level_plan.text == payload["text"]
    assert updated_day.high_level_plan.intentions == payload["intentions"]
    assert updated_day.status.value == "STARTED"
    assert updated_day.starts_at == datetime(2026, 3, 10, 10, tzinfo=UTC)
    assert updated_day.ends_at == datetime(2026, 3, 11, 6, tzinfo=UTC)


@pytest.mark.asyncio
async def test_rescheduling_a_day_keeps_one_of_every_routine(authenticated_client):
    client = await authenticated_client()
    task_definition = client.post(
        "/task-definitions/create",
        json={"name": "Stretch", "description": "", "type": "CHORE"},
    ).json()
    created = client.post(
        "/routine-definitions/create",
        json={
            "name": "Morning",
            "category": "HYGIENE",
            "routine_definition_schedule": {"frequency": "DAILY"},
            "tasks": [
                {"task_definition_id": task_definition["id"], "name": "Stretch"},
            ],
        },
    )
    assert created.status_code == 201, created.json()
    today = DayClock().today()
    template = await DayTemplateRepository().search_one(
        value_objects.DayTemplateQuery(slug="default")
    )
    await DayRepository().put(DayEntity.create_for_date(today, template=template))

    for _ in range(2):
        response = client.put("/days/today/reschedule")
        assert response.status_code == 200

    routines = await RoutineRepository().search(value_objects.RoutineQuery(date=today))
    tasks = await TaskRepository().search(value_objects.TaskQuery(date=today))
    assert [routine.name for routine in routines] == ["Morning"]
    assert [task.name for task in tasks] == ["Stretch"]


@pytest.mark.asyncio
async def test_system_prompt_preview(authenticated_client):
    client = await authenticated_client()

    response = client.get("/me/llm/system-prompt-preview")

    assert response.status_code == 200
    assert list(response.json()) == ["rendered_prompt"]
    assert response.json()["rendered_prompt"]

"""E2E tests for the /me endpoints."""

from uuid import UUID

import pytest

from lykke.core.utils.dates import get_current_date
from lykke.domain import value_objects
from lykke.domain.entities.day import DayEntity
from lykke.infrastructure.repositories import (
    DayRepository,
    DayTemplateRepository,
)


@pytest.mark.asyncio
async def test_update_today_high_level_plan_persists(authenticated_client):
    client = await authenticated_client()

    # Create today's day so reschedule can run
    today = get_current_date()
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
        json={"high_level_plan": payload},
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


@pytest.mark.asyncio
async def test_system_prompt_preview(authenticated_client):
    client = await authenticated_client()

    response = client.get("/me/llm/system-prompt-preview")

    assert response.status_code == 200
    assert list(response.json()) == ["rendered_prompt"]
    assert response.json()["rendered_prompt"]

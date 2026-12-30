"""E2E tests for task definition routes."""

import pytest


@pytest.mark.asyncio
async def test_create_task_definition(authenticated_client) -> None:
    client, user = await authenticated_client()

    response = client.post(
        "/task-definitions/create",
        json={"name": "Dishes", "description": "Wash up", "type": "CHORE"},
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Dishes"
    assert response.json()["user_id"] == str(user.id)

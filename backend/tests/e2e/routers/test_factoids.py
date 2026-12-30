"""E2E tests for factoid routes."""

import pytest


@pytest.mark.asyncio
async def test_create_factoid(authenticated_client) -> None:
    client, user = await authenticated_client()

    response = client.post("/factoids/create", json={"content": "Likes tea"})

    assert response.status_code == 201
    assert response.json()["content"] == "Likes tea"
    assert response.json()["user_id"] == str(user.id)

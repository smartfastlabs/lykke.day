"""E2E tests for the /settings endpoints."""

import pytest


@pytest.mark.asyncio
async def test_get_settings(authenticated_client):
    client = await authenticated_client()

    response = client.get("/settings")

    assert response.status_code == 200
    assert response.json()["name"] == "Test"
    assert response.json()["template_defaults"] == ["default"] * 7


@pytest.mark.asyncio
async def test_update_settings_changes_only_what_was_sent(authenticated_client):
    client = await authenticated_client()
    week = ["m", "t", "w", "th", "f", "sa", "su"]
    client.put("/settings", json={"timezone": "America/Chicago"})

    response = client.put("/settings", json={"name": "Sam", "template_defaults": week})

    assert response.status_code == 200
    saved = client.get("/settings").json()
    assert saved == response.json()
    assert (saved["name"], saved["timezone"]) == ("Sam", "America/Chicago")
    assert saved["template_defaults"] == week


@pytest.mark.asyncio
async def test_update_settings_requires_seven_defaults(authenticated_client):
    client = await authenticated_client()

    response = client.put("/settings", json={"template_defaults": ["only-one"]})

    assert response.status_code == 422

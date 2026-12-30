"""E2E tests for usecase config routes."""

import pytest

from lykke.core.config import settings
from lykke.core.utils.dates import get_current_date
from lykke.infrastructure.repositories import UseCaseConfigRepository
from tests.e2e.conftest import schedule_day_for_user


@pytest.mark.asyncio
async def test_user_status_checkin_preview_returns_none_without_llm_provider(
    authenticated_client,
) -> None:
    """Preview endpoint should return null when user has no LLM provider."""
    client, _ = await authenticated_client()

    response = client.post("/usecase-configs/user_status_use_case/checkin-preview")

    assert response.status_code == 200
    assert response.json() is None


@pytest.mark.asyncio
async def test_usecase_config_can_be_saved_read_and_deleted(
    authenticated_client,
) -> None:
    client, user = await authenticated_client()
    assert client.get("/usecase-configs/notification").status_code == 404

    saved = client.put(
        "/usecase-configs/notification",
        json={"user_amendments": ["Never mention the weather"]},
    )

    assert saved.status_code == 200
    assert saved.json()["user_amendments"] == ["Never mention the weather"]
    assert "Never mention the weather" in saved.json()["rendered_prompt"]
    read = client.get("/usecase-configs/notification")
    assert read.status_code == 200
    assert read.json() == saved.json()

    [config] = await UseCaseConfigRepository(user=user).all()
    deleted = client.delete(f"/usecase-configs/{config.id}")

    assert deleted.status_code == 204
    assert client.get("/usecase-configs/notification").status_code == 404


@pytest.mark.asyncio
async def test_llm_preview_is_null_without_llm_provider(authenticated_client) -> None:
    client, _ = await authenticated_client()

    response = client.get("/usecase-configs/notification/llm-preview")

    assert response.status_code == 200
    assert response.json() is None


@pytest.mark.asyncio
@pytest.mark.parametrize("provider", ["openai", "anthropic"])
@pytest.mark.parametrize("usecase", ["notification", "user_status_use_case"])
async def test_llm_preview_shows_what_would_be_sent(
    authenticated_client, monkeypatch, provider, usecase
) -> None:
    client, user = await authenticated_client()
    monkeypatch.setattr(settings, f"{provider.upper()}_API_KEY", "test-key")
    await schedule_day_for_user(user.id, get_current_date(user.settings.timezone))
    saved = client.put("/me", json={"settings": {"llm_provider": provider}})
    assert saved.status_code == 200

    response = client.get(f"/usecase-configs/{usecase}/llm-preview")

    assert response.status_code == 200
    assert response.json()["llm_provider"] == provider
    assert [message["role"] for message in response.json()["messages"]] == [
        "system",
        "user",
    ]

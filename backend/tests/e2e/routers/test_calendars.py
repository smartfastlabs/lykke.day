"""E2E tests for calendars router endpoints."""

import asyncio
from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from lykke.domain.entities import AuthTokenEntity, CalendarEntity
from lykke.infrastructure.database.tables import calendars_tbl
from lykke.infrastructure.database.utils import get_write_engine
from lykke.infrastructure.gateways import google
from lykke.infrastructure.repositories import (
    AuthTokenRepository,
    CalendarEntryRepository,
    CalendarRepository,
)
from tests.support.fake_google_calendar import FakeGoogleCalendar


@pytest.mark.asyncio
async def test_list_calendars(authenticated_client):
    """Test listing calendars."""
    client, user = await authenticated_client()

    # Create an auth token first (calendar depends on it)
    auth_token_repo = AuthTokenRepository(user=user)
    auth_token = AuthTokenEntity(
        id=uuid4(),
        user_id=user.id,
        platform="google",
        token="test_token",
        refresh_token="refresh_token",
    )
    auth_token = await auth_token_repo.put(auth_token)

    # Create a calendar via repository
    calendar_repo = CalendarRepository(user=user)
    calendar = CalendarEntity(
        user_id=user.id,
        name="Test Calendar",
        auth_token_id=auth_token.id,
        platform="google",
        platform_id="test-platform-id",
    )
    await calendar_repo.put(calendar)

    response = client.post("/calendars/", json={"limit": 50, "offset": 0})

    assert response.status_code == 200
    data = response.json()
    assert isinstance(data, dict)
    assert "items" in data
    assert "total" in data
    assert "limit" in data
    assert "offset" in data
    assert isinstance(data["items"], list)
    assert len(data["items"]) > 0


@pytest.mark.asyncio
async def test_get_calendar(authenticated_client):
    """Test getting a single calendar by UUID."""
    client, user = await authenticated_client()

    # Create an auth token first
    auth_token_repo = AuthTokenRepository(user=user)
    auth_token = AuthTokenEntity(
        id=uuid4(),
        user_id=user.id,
        platform="google",
        token="test_token",
        refresh_token="refresh_token",
    )
    auth_token = await auth_token_repo.put(auth_token)

    # Create a calendar via repository
    calendar_repo = CalendarRepository(user=user)
    calendar = CalendarEntity(
        user_id=user.id,
        name="Get Test Calendar",
        auth_token_id=auth_token.id,
        platform="google",
        platform_id="test-platform-id",
    )
    calendar = await calendar_repo.put(calendar)

    # Get the specific calendar
    response = client.get(f"/calendars/{calendar.id}")

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(calendar.id)
    assert data["name"] == "Get Test Calendar"
    assert data["user_id"] == str(user.id)


@pytest.mark.asyncio
async def test_get_calendar_not_found(authenticated_client):
    """Test getting a non-existent calendar returns 404."""
    client, _user = await authenticated_client()

    fake_id = uuid4()
    response = client.get(f"/calendars/{fake_id}")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_update_calendar(authenticated_client):
    """Test updating an existing calendar."""
    client, user = await authenticated_client()

    # Create an auth token first
    auth_token_repo = AuthTokenRepository(user=user)
    auth_token = AuthTokenEntity(
        id=uuid4(),
        user_id=user.id,
        platform="google",
        token="test_token",
        refresh_token="refresh_token",
    )
    auth_token = await auth_token_repo.put(auth_token)

    # Create a calendar via repository
    calendar_repo = CalendarRepository(user=user)
    calendar = CalendarEntity(
        user_id=user.id,
        name="Update Test Calendar",
        auth_token_id=auth_token.id,
        platform="google",
        platform_id="update-test-id",
    )
    calendar = await calendar_repo.put(calendar)
    calendar_id = calendar.id

    # Update the calendar
    update_data = {
        "user_id": str(user.id),
        "name": "Updated Calendar Name",
        "auth_token_id": str(auth_token.id),
        "platform": "google",
        "platform_id": "update-test-id",
    }
    response = client.put(f"/calendars/{calendar_id}", json=update_data)

    assert response.status_code == 200
    data = response.json()
    assert data["id"] == str(calendar_id)
    assert data["name"] == "Updated Calendar Name"


@pytest.mark.asyncio
async def test_update_calendar_not_found(authenticated_client):
    """Test updating a non-existent calendar returns 404."""
    client, user = await authenticated_client()

    # Create an auth token first
    auth_token_repo = AuthTokenRepository(user=user)
    auth_token = AuthTokenEntity(
        id=uuid4(),
        user_id=user.id,
        platform="google",
        token="test_token",
        refresh_token="refresh_token",
    )
    auth_token = await auth_token_repo.put(auth_token)

    fake_id = uuid4()
    update_data = {
        "user_id": str(user.id),
        "name": "Does Not Exist",
        "auth_token_id": str(auth_token.id),
        "platform": "google",
        "platform_id": "test-id",
    }
    response = client.put(f"/calendars/{fake_id}", json=update_data)

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_delete_calendar(authenticated_client):
    """Test deleting a calendar."""
    client, user = await authenticated_client()

    # Create an auth token first
    auth_token_repo = AuthTokenRepository(user=user)
    auth_token = AuthTokenEntity(
        id=uuid4(),
        user_id=user.id,
        platform="google",
        token="test_token",
        refresh_token="refresh_token",
    )
    auth_token = await auth_token_repo.put(auth_token)

    # Create a calendar via repository
    calendar_repo = CalendarRepository(user=user)
    calendar = CalendarEntity(
        user_id=user.id,
        name="Delete Test Calendar",
        auth_token_id=auth_token.id,
        platform="google",
        platform_id="delete-test-id",
    )
    calendar = await calendar_repo.put(calendar)
    calendar_id = calendar.id

    # Delete the calendar
    response = client.delete(f"/calendars/{calendar_id}")

    assert response.status_code == 200

    # Verify it's gone
    get_response = client.get(f"/calendars/{calendar_id}")
    assert get_response.status_code == 404


@pytest.mark.asyncio
async def test_delete_calendar_not_found(authenticated_client):
    """Test deleting a non-existent calendar returns 404."""
    client, _user = await authenticated_client()

    fake_id = uuid4()
    response = client.delete(f"/calendars/{fake_id}")

    assert response.status_code == 404


@pytest.mark.asyncio
async def test_list_calendars_pagination(authenticated_client):
    """Test pagination parameters for listing calendars."""
    client, user = await authenticated_client()

    # Create an auth token first
    auth_token_repo = AuthTokenRepository(user=user)
    auth_token = AuthTokenEntity(
        id=uuid4(),
        user_id=user.id,
        platform="google",
        token="test_token",
        refresh_token="refresh_token",
    )
    auth_token = await auth_token_repo.put(auth_token)

    # Create multiple calendars
    calendar_repo = CalendarRepository(user=user)
    for i in range(3):
        calendar = CalendarEntity(
            user_id=user.id,
            name=f"Pagination Test {i}",
            auth_token_id=auth_token.id,
            platform="google",
            platform_id=f"pagination-test-{i}",
        )
        await calendar_repo.put(calendar)

    # Test pagination
    response = client.post("/calendars/", json={"limit": 2, "offset": 0})

    assert response.status_code == 200
    data = response.json()
    assert len(data["items"]) <= 2
    assert data["limit"] == 2
    assert data["offset"] == 0
    assert "has_next" in data
    assert "has_previous" in data


@pytest.fixture
def fake_google(monkeypatch):
    """The real Google gateway, talking to a fake Google."""
    fake = FakeGoogleCalendar()
    monkeypatch.setattr(google, "build", lambda *_args, **_kwargs: fake)
    return fake


async def _create_google_calendar(user) -> CalendarEntity:
    token = await AuthTokenRepository(user=user).put(
        AuthTokenEntity(user_id=user.id, platform="google", token="t")
    )
    return await CalendarRepository(user=user).put(
        CalendarEntity(
            user_id=user.id,
            name="Me",
            platform="google",
            platform_id=f"{uuid4()}@example.com",
            auth_token_id=token.id,
        )
    )


@pytest.mark.asyncio
async def test_turning_sync_on_and_syncing_now(authenticated_client, fake_google):
    client, user = await authenticated_client()
    calendar = await _create_google_calendar(user)
    event_id = uuid4().hex
    fake_google.add(event_id, "Dentist", datetime.now(UTC) + timedelta(days=1))

    # Off until asked for.
    assert client.post("/calendars/sync", json={}).status_code == 200
    assert fake_google.list_calls == []

    turned_on = client.put(f"/calendars/{calendar.id}", json={"sync_enabled": True})
    assert turned_on.json()["sync_enabled"] is True
    synced = client.post(f"/calendars/{calendar.id}/sync", json={}).json()

    assert synced["last_sync_at"] is not None
    assert synced["sync_error"] is None
    entries = await CalendarEntryRepository(user=user).all()
    assert [entry.platform_id for entry in entries] == [event_id]

    turned_off = client.put(f"/calendars/{calendar.id}", json={"sync_enabled": False})
    assert turned_off.json()["sync_enabled"] is False


@pytest.mark.asyncio
async def test_a_change_made_during_a_sync_is_kept(authenticated_client, fake_google):
    client, user = await authenticated_client()
    calendar = await _create_google_calendar(user)
    client.put(f"/calendars/{calendar.id}", json={"sync_enabled": True})

    def turn_off() -> None:
        # Runs on the gateway's own thread, while the sync is waiting for Google.
        async def update() -> None:
            async with get_write_engine().begin() as conn:
                await conn.execute(
                    calendars_tbl.update()
                    .where(calendars_tbl.c.id == calendar.id)
                    .values(sync_enabled=False)
                )

        asyncio.run(update())

    fake_google.on_list = turn_off
    synced = client.post(f"/calendars/{calendar.id}/sync", json={}).json()

    assert synced["sync_enabled"] is False

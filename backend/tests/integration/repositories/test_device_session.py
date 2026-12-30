"""Integration tests for DeviceSessionRepository."""

from datetime import UTC, datetime, timedelta
from uuid import uuid4

import pytest

from lykke.core.exceptions import NotFoundError
from lykke.domain import value_objects
from lykke.domain.entities import DeviceSessionEntity
from lykke.infrastructure.repositories import DeviceSessionRepository


def _session(user, name: str = "iPhone", **kwargs) -> DeviceSessionEntity:
    return DeviceSessionEntity(
        user_id=user.id, token_hash=uuid4().hex, name=name, **kwargs
    )


@pytest.mark.asyncio
async def test_insert_and_search_by_last_seen(device_session_repo, test_user):
    now = datetime.now(UTC)
    old = _session(test_user, "Old", last_seen_at=now - timedelta(days=2))
    new = _session(test_user, "New", last_seen_at=now)
    await device_session_repo.insert(old)
    await device_session_repo.insert(new)

    result = await device_session_repo.search(
        value_objects.DeviceSessionQuery(order_by="last_seen_at", order_by_desc=True)
    )

    assert result == [new, old]


@pytest.mark.asyncio
async def test_put_updates_but_never_brings_a_removed_device_back(
    device_session_repo, test_user
):
    session = _session(test_user)
    await device_session_repo.insert(session)
    seen = session.mark_seen(datetime.now(UTC) + timedelta(days=1))

    await device_session_repo.put(seen)
    saved = await device_session_repo.get(session.id)
    assert saved.last_seen_at == seen.last_seen_at

    await device_session_repo.delete(session)
    await device_session_repo.put(seen)
    with pytest.raises(NotFoundError):
        await device_session_repo.get(session.id)


@pytest.mark.asyncio
async def test_user_isolation(device_session_repo, test_user, create_test_user):
    session = _session(test_user)
    await device_session_repo.insert(session)
    other_repo = DeviceSessionRepository(user=await create_test_user())

    with pytest.raises(NotFoundError):
        await other_repo.get(session.id)
    await other_repo.put(session.clone(name="Mine now"))

    assert (await device_session_repo.get(session.id)).name == "iPhone"

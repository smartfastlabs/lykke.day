"""Integration tests for PushSubscriptionRepository."""

from uuid import uuid4

import pytest

from lykke.core.exceptions import NotFoundError
from lykke.domain.entities import PushSubscriptionEntity


@pytest.mark.asyncio
async def test_get(push_subscription_repo):
    """Test getting a push subscription by ID."""
    subscription = PushSubscriptionEntity(
        id=uuid4(),
        device_name="Test Device",
        endpoint="https://example.com/push",
        p256dh="p256dh_key",
        auth="auth_key",
    )
    await push_subscription_repo.put(subscription)

    result = await push_subscription_repo.get(subscription.id)

    assert result.id == subscription.id
    assert result.device_name == "Test Device"


@pytest.mark.asyncio
async def test_get_not_found(push_subscription_repo):
    """Test getting a non-existent push subscription raises NotFoundError."""
    with pytest.raises(NotFoundError):
        await push_subscription_repo.get(uuid4())


@pytest.mark.asyncio
async def test_put(push_subscription_repo):
    """Test creating a new push subscription."""
    subscription = PushSubscriptionEntity(
        id=uuid4(),
        device_name="New Device",
        endpoint="https://example.com/push",
        p256dh="p256dh_key",
        auth="auth_key",
    )

    result = await push_subscription_repo.put(subscription)

    assert result.device_name == "New Device"
    assert result.endpoint == "https://example.com/push"


@pytest.mark.asyncio
async def test_all(push_subscription_repo):
    """Test getting all push subscriptions."""
    sub1 = PushSubscriptionEntity(
        id=uuid4(),
        device_name="Device 1",
        endpoint="https://example.com/push1",
        p256dh="p256dh_key1",
        auth="auth_key1",
    )
    sub2 = PushSubscriptionEntity(
        id=uuid4(),
        device_name="Device 2",
        endpoint="https://example.com/push2",
        p256dh="p256dh_key2",
        auth="auth_key2",
    )
    await push_subscription_repo.put(sub1)
    await push_subscription_repo.put(sub2)

    all_subs = await push_subscription_repo.all()

    sub_ids = [s.id for s in all_subs]
    assert sub1.id in sub_ids
    assert sub2.id in sub_ids

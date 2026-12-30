"""Subscribing devices to notifications, and renaming them."""

import pytest

from lykke.application.commands.push_subscription import (
    CreatePushSubscriptionCommand,
    CreatePushSubscriptionHandler,
    UpdatePushSubscriptionCommand,
    UpdatePushSubscriptionHandler,
)
from lykke.domain.entities import PushSubscriptionEntity
from lykke.domain.value_objects import PushSubscriptionUpdateObject
from lykke.infrastructure.repositories import PushSubscriptionRepository


def _subscription(name: str) -> PushSubscriptionEntity:
    return PushSubscriptionEntity(
        device_name=name, endpoint="https://push.example.com/1", p256dh="a", auth="b"
    )


@pytest.mark.asyncio
async def test_subscribing_a_device_again_renames_it(handlers) -> None:
    handler = handlers.create(CreatePushSubscriptionHandler)
    for name in ("Phone", "Old phone"):
        await handler.handle(
            CreatePushSubscriptionCommand(subscription=_subscription(name))
        )

    [saved] = await PushSubscriptionRepository().all()
    assert saved.device_name == "Old phone"


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("update", "expected"),
    [
        (PushSubscriptionUpdateObject(device_name="Tablet"), "Tablet"),
        (PushSubscriptionUpdateObject(cleared=frozenset({"device_name"})), None),
    ],
)
async def test_a_device_can_be_renamed(handlers, update, expected) -> None:
    subscription = await PushSubscriptionRepository().put(_subscription("Phone"))

    await handlers.create(UpdatePushSubscriptionHandler).handle(
        UpdatePushSubscriptionCommand(
            subscription_id=subscription.id, update_data=update
        )
    )

    saved = await PushSubscriptionRepository().get(subscription.id)
    assert saved.device_name == expected

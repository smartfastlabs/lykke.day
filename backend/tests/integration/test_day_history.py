"""What was sent and said during a day, which runs from 3:00am to 3:00am."""

from datetime import timedelta

import pytest

from lykke.application.queries.day_context_parts import (
    GetDayMessagesHandler,
    GetDayMessagesQuery,
    GetDayPushNotificationsHandler,
    GetDayPushNotificationsQuery,
)
from lykke.core.utils.dates import DayClock
from lykke.domain.entities import MessageEntity, PushNotificationEntity
from lykke.domain.value_objects import MessageRole
from lykke.infrastructure.repositories import PushNotificationRepository


def _moments() -> dict[str, object]:
    starts_at, ends_at = DayClock().bounds(DayClock().today())
    return {
        "late last night": starts_at - timedelta(minutes=1),
        "tonight": ends_at - timedelta(minutes=1),
        "this morning": starts_at + timedelta(minutes=1),
        "early tomorrow": ends_at + timedelta(minutes=1),
    }


@pytest.mark.asyncio
async def test_messages_of_a_day_are_oldest_first(handlers, message_repo) -> None:
    for content, moment in _moments().items():
        await message_repo.put(
            MessageEntity(role=MessageRole.USER, content=content, created_at=moment)
        )

    messages = await handlers.query_factory.create(GetDayMessagesHandler).handle(
        GetDayMessagesQuery(date=DayClock().today())
    )

    assert [message.content for message in messages] == ["this morning", "tonight"]


@pytest.mark.asyncio
async def test_notifications_of_a_day_are_newest_first(handlers) -> None:
    for content, moment in _moments().items():
        await PushNotificationRepository().put(
            PushNotificationEntity(content=content, status="success", sent_at=moment)
        )

    notifications = await handlers.query_factory.create(
        GetDayPushNotificationsHandler
    ).handle(GetDayPushNotificationsQuery(date=DayClock().today()))

    assert [item.content for item in notifications] == ["tonight", "this morning"]

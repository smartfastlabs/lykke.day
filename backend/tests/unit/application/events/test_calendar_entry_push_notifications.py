"""Unit tests for CalendarEntryPushNotificationHandler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any
from uuid import UUID, uuid4

import pytest

from lykke.application.background import collect_commands
from lykke.application.commands.push_subscription import SendPushNotificationCommand
from lykke.application.events.handlers.calendar_entry_push_notifications import (
    CalendarEntryPushNotificationHandler,
)
from lykke.domain import value_objects
from lykke.domain.entities import (
    CalendarEntryEntity,
    PushSubscriptionEntity,
    UserEntity,
)
from lykke.domain.events.base import DomainEvent
from lykke.domain.events.calendar_entry_events import (
    CalendarEntryCreatedEvent,
    CalendarEntryDeletedEvent,
    CalendarEntryUpdatedEvent,
)
from tests.support.dobles import (
    create_calendar_entry_repo_double,
    create_push_subscription_repo_double,
    create_read_only_repos_double,
    create_uow_double,
    create_uow_factory_double,
)

USER = UserEntity(name="Test")
SUBSCRIPTION = PushSubscriptionEntity(
    user_id=USER.id,
    endpoint="https://example.com/push/entry",
    p256dh="p256dh",
    auth="auth",
)


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self, user: object) -> object:
        _ = user
        return self._ro_repos


def _build_entry(
    attendance_status: value_objects.CalendarEntryAttendanceStatus | None = None,
) -> CalendarEntryEntity:
    return CalendarEntryEntity(
        user_id=USER.id,
        name="Daily standup",
        calendar_id=uuid4(),
        platform_id="event-1",
        platform="google",
        status="confirmed",
        attendance_status=attendance_status,
        starts_at=datetime(2025, 11, 27, 10, 0, tzinfo=UTC),
        ends_at=datetime(2025, 11, 27, 10, 30, tzinfo=UTC),
        frequency=value_objects.TaskFrequency.ONCE,
    )


def _updated(entry_id: UUID, **changes: Any) -> CalendarEntryUpdatedEvent:
    return CalendarEntryUpdatedEvent(
        user_id=USER.id,
        calendar_entry_id=entry_id,
        update_object=value_objects.CalendarEntryUpdateObject(**changes),
    )


async def _notifications_for(
    event: DomainEvent,
    entry: CalendarEntryEntity | Exception | None,
    subscriptions: tuple[PushSubscriptionEntity, ...] = (SUBSCRIPTION,),
) -> list[SendPushNotificationCommand]:
    """Handle an event, and get the notifications to send once it's saved."""

    async def all_subscriptions() -> list[PushSubscriptionEntity]:
        return list(subscriptions)

    async def get_entry(_: Any) -> CalendarEntryEntity | None:
        if isinstance(entry, Exception):
            raise entry
        return entry

    push_subscription_repo = create_push_subscription_repo_double()
    push_subscription_repo.all = all_subscriptions
    calendar_entry_repo = create_calendar_entry_repo_double()
    calendar_entry_repo.get = get_entry
    handler = CalendarEntryPushNotificationHandler(
        user=USER,
        repository_factory=_RepositoryFactory(
            create_read_only_repos_double(
                push_subscription_repo=push_subscription_repo,
                calendar_entry_repo=calendar_entry_repo,
            )
        ),
        uow_factory=create_uow_factory_double(create_uow_double()),
    )
    with collect_commands() as commands:
        await handler.handle(event)
    return commands


@pytest.mark.asyncio
async def test_notifies_about_new_and_changed_entries() -> None:
    entry = _build_entry()
    created = CalendarEntryCreatedEvent(user_id=USER.id, calendar_entry_id=entry.id)

    for event in (created, _updated(entry.id, name="Updated")):
        [command] = await _notifications_for(event, entry)
        assert command.subscriptions == [SUBSCRIPTION]
        assert command.referenced_entities == [
            value_objects.LLMReferencedEntitySnapshot(
                entity_type="calendar_entry", entity_id=entry.id
            )
        ]


@pytest.mark.asyncio
async def test_skips_without_subscriptions() -> None:
    entry = _build_entry()
    event = CalendarEntryCreatedEvent(user_id=USER.id, calendar_entry_id=entry.id)

    assert await _notifications_for(event, entry, subscriptions=()) == []


@pytest.mark.asyncio
async def test_skips_entries_the_owner_is_not_going_to() -> None:
    entry = _build_entry(value_objects.CalendarEntryAttendanceStatus.NOT_GOING)

    assert await _notifications_for(_updated(entry.id, name="Updated"), entry) == []


@pytest.mark.asyncio
async def test_skips_an_entry_that_is_being_marked_as_missed() -> None:
    """Handlers run before the commit, so the entry itself doesn't say it yet."""
    entry = _build_entry()
    event = _updated(
        entry.id, attendance_status=value_objects.CalendarEntryAttendanceStatus.MISSED
    )

    assert await _notifications_for(event, entry) == []


@pytest.mark.asyncio
async def test_uses_the_snapshot_of_a_deleted_entry() -> None:
    event = CalendarEntryDeletedEvent(
        user_id=USER.id,
        calendar_entry_id=uuid4(),
        entry_snapshot={
            "id": "entry",
            "name": "Old event",
            "starts_at": datetime(2025, 11, 27, 9, 0, tzinfo=UTC).isoformat(),
            "ends_at": None,
            "calendar_id": str(uuid4()),
            "platform_id": "platform-id",
            "status": "cancelled",
        },
    )

    assert await _notifications_for(event, AssertionError("It's gone")) != []


@pytest.mark.asyncio
@pytest.mark.parametrize("entry", [RuntimeError("not found"), None])
async def test_skips_an_entry_that_cannot_be_loaded(entry: Exception | None) -> None:
    event = CalendarEntryCreatedEvent(user_id=USER.id, calendar_entry_id=uuid4())

    assert await _notifications_for(event, entry) == []


@pytest.mark.asyncio
async def test_ignores_other_events() -> None:
    @dataclass(frozen=True, kw_only=True)
    class _OtherEvent(DomainEvent):
        pass

    assert await _notifications_for(_OtherEvent(user_id=USER.id), _build_entry()) == []


@pytest.mark.asyncio
async def test_a_failing_payload_does_not_stop_the_change(
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    def raise_payload(*_: Any, **__: Any) -> None:
        raise RuntimeError("payload error")

    monkeypatch.setattr(
        "lykke.application.events.handlers.calendar_entry_push_notifications."
        "build_notification_payload_for_calendar_entry_change",
        raise_payload,
    )
    entry = _build_entry()

    assert await _notifications_for(_updated(entry.id, name="Updated"), entry) == []

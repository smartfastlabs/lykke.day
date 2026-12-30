"""What somebody is told when their Google Calendar changes."""

import json
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from freezegun import freeze_time

from lykke.application.commands.calendar import SyncCalendarCommand, SyncCalendarHandler
from lykke.application.commands.notifications import (
    CalendarEntryNotificationCommand,
    CalendarEntryNotificationHandler,
)
from lykke.application.commands.push_subscription import SendPushNotificationCommand
from lykke.application.events import domain_event_signal, register_all_handlers
from lykke.application.events.handlers.base import DomainEventHandler
from lykke.domain.entities import (
    AuthTokenEntity,
    CalendarEntity,
    PushSubscriptionEntity,
)
from lykke.infrastructure.gateways import google
from lykke.infrastructure.repositories import PushNotificationRepository
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import build_domain_event_handler
from tests.support.fake_google_calendar import FakeGoogleCalendar

NOW = datetime(2026, 3, 10, 15, 0, tzinfo=UTC)
AT_NOON = NOW + timedelta(hours=2)


class Setup:
    """A fake Google, and what Lykke says about the calendar in it."""

    def __init__(self, calendar, handlers, background, push_subscription_repo) -> None:
        self.google = FakeGoogleCalendar()
        self._calendar_id = calendar.id
        self._handlers = handlers
        self._background = background
        self._push_subscription_repo = push_subscription_repo

    async def sync(self) -> list[str]:
        """Sync, and return the notifications about it."""
        self._background.commands.clear()
        calendar = await self._handlers.create(SyncCalendarHandler).handle(
            SyncCalendarCommand(calendar_id=self._calendar_id)
        )
        assert calendar.sync_error is None
        return [
            f"{command.content.title}: {command.content.body}"
            for command in self._background.commands
            if isinstance(command, SendPushNotificationCommand)
        ]

    async def reminders_at(self, moment: datetime) -> list[str]:
        """Return what is sent as a reminder at a moment."""
        # Without a device, reminders are only written down.
        for subscription in await self._push_subscription_repo.all():
            await self._push_subscription_repo.delete(subscription)
        with freeze_time(moment, real_asyncio=True):
            await self._handlers.create(CalendarEntryNotificationHandler).handle(
                CalendarEntryNotificationCommand()
            )
        return [
            json.loads(notification.content)["title"]
            for notification in await PushNotificationRepository().all()
        ]


@pytest_asyncio.fixture
async def setup(
    auth_token_repo,
    calendar_repo,
    push_subscription_repo,
    handlers,
    background,
    pubsub,
    user_settings,
    monkeypatch,
):
    class _SettingsStore:
        def get(self):
            return user_settings

    register_all_handlers(
        ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
        uow_factory=SqlAlchemyUnitOfWorkFactory(
            pubsub_gateway=pubsub, background=background
        ),
        user_settings_store=_SettingsStore(),
        handler_factory=build_domain_event_handler,
    )
    token = await auth_token_repo.put(AuthTokenEntity(platform="google", token="t"))
    calendar = await calendar_repo.put(
        CalendarEntity(
            name="Me",
            platform="google",
            platform_id="me@example.com",
            auth_token_id=token.id,
            sync_enabled=True,
        )
    )
    await push_subscription_repo.put(
        PushSubscriptionEntity(endpoint="https://push.example", p256dh="p", auth="a")
    )
    setup = Setup(calendar, handlers, background, push_subscription_repo)
    monkeypatch.setattr(google, "build", lambda *_args, **_kwargs: setup.google)
    with freeze_time(NOW, real_asyncio=True):
        yield setup
    domain_event_signal.disconnect(DomainEventHandler._dispatch_event)


@pytest.mark.asyncio
async def test_says_nothing_about_cancelled_events(setup) -> None:
    setup.google.add("dentist", "Dentist", AT_NOON)
    setup.google.add_weekly("standup", "Standup", AT_NOON, count=3)
    assert await setup.sync() == [
        "Calendar event created: Dentist",
        "Calendar event created: Standup",
    ]

    setup.google.cancel("dentist")
    assert await setup.sync() == []

    setup.google.cancel(setup.google.occurrence_id("standup", AT_NOON))
    assert await setup.sync() == []

    setup.google.cancel_series("standup")
    assert await setup.sync() == []


@pytest.mark.asyncio
@pytest.mark.parametrize("is_cancelled", [False, True])
async def test_reminds_only_of_what_is_still_on(setup, is_cancelled: bool) -> None:
    """Also when it was a single event at first, which has another ID in Google."""
    setup.google.add("dentist", "Dentist", AT_NOON)
    setup.google.add("lunch", "Lunch", AT_NOON)
    await setup.sync()
    setup.google.repeat_weekly("lunch", count=3)
    await setup.sync()

    if is_cancelled:
        setup.google.cancel("dentist")
        setup.google.cancel(setup.google.occurrence_id("lunch", AT_NOON))
        await setup.sync()

    expected = [] if is_cancelled else ["Dentist", "Lunch"]
    ten_minutes_before = AT_NOON - timedelta(minutes=10)
    assert sorted(await setup.reminders_at(ten_minutes_before)) == expected

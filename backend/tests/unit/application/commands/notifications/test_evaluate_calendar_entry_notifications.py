"""Unit tests for CalendarEntryNotificationHandler."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, date as dt_date, datetime, timedelta
from uuid import NAMESPACE_DNS, uuid4, uuid5

import pytest
from dobles import allow
from freezegun import freeze_time

from lykke.application.commands.notifications import (
    CalendarEntryNotificationCommand,
    CalendarEntryNotificationHandler,
)
from lykke.application.repositories import (
    PushNotificationRepositoryReadOnlyProtocol,
)
from lykke.domain import value_objects
from lykke.domain.entities import (
    CalendarEntryEntity,
    DayEntity,
    DayTemplateEntity,
    PushNotificationEntity,
    PushSubscriptionEntity,
)
from lykke.domain.events.day_events import AlarmTriggeredEvent
from lykke.domain.value_objects import UserSettings
from tests.support.dobles import (
    create_calendar_entry_repo_double,
    create_day_repo_double,
    create_push_subscription_repo_double,
    create_read_only_repos_double,
    create_repo_double,
    create_uow_double,
    create_uow_factory_double,
)


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self) -> object:
        return self._ro_repos


@dataclass
class _Recorder:
    commands: list[object]

    async def handle(self, command: object) -> None:
        self.commands.append(command)


def _build_settings(
    *,
    timezone: str | None = "UTC",
    rules: list[value_objects.CalendarEntryNotificationRule],
) -> UserSettings:
    user_settings = value_objects.UserSettings(
        template_defaults=["default"] * 7,
        timezone=timezone,
        calendar_entry_notification_settings=value_objects.CalendarEntryNotificationSettings(
            enabled=True,
            rules=rules,
        ),
    )
    return user_settings


def _build_entry(
    starts_at: datetime,
    *,
    name: str = "Team Sync",
    attendance_status: value_objects.CalendarEntryAttendanceStatus | None = None,
) -> CalendarEntryEntity:
    return CalendarEntryEntity(
        name=name,
        calendar_id=uuid4(),
        platform_id="platform-1",
        platform="google",
        status="confirmed",
        attendance_status=attendance_status,
        starts_at=starts_at,
        frequency=value_objects.TaskFrequency.ONCE,
    )


def _allow_calendar_entry_search(
    calendar_entry_repo: object, today: dt_date, entry: CalendarEntryEntity
) -> None:
    allow(calendar_entry_repo).search.with_args(
        value_objects.CalendarEntryQuery(date=today)
    ).and_return([entry])
    allow(calendar_entry_repo).search.with_args(
        value_objects.CalendarEntryQuery(date=today + timedelta(days=1))
    ).and_return([])


@pytest.mark.asyncio
@freeze_time("2026-02-01 10:00:00")
async def test_calendar_entry_push_sends_notification() -> None:
    now = datetime(2026, 2, 1, 10, 0, tzinfo=UTC)
    entry = _build_entry(now + timedelta(minutes=5))
    rules = [
        value_objects.CalendarEntryNotificationRule(
            channel=value_objects.CalendarEntryNotificationChannel.PUSH,
            minutes_before=5,
        )
    ]

    calendar_entry_repo = create_calendar_entry_repo_double()
    _allow_calendar_entry_search(calendar_entry_repo, now.date(), entry)

    push_subscription_repo = create_push_subscription_repo_double()
    allow(push_subscription_repo).all.and_return(
        [
            PushSubscriptionEntity(
                endpoint="https://example.com/push/1",
                p256dh="p256dh",
                auth="auth",
            )
        ]
    )

    push_notification_repo = create_repo_double(
        PushNotificationRepositoryReadOnlyProtocol
    )
    allow(push_notification_repo).search.and_return([])

    ro_repos = create_read_only_repos_double(
        calendar_entry_repo=calendar_entry_repo,
        push_subscription_repo=push_subscription_repo,
        push_notification_repo=push_notification_repo,
    )
    uow = create_uow_double()
    uow_factory = create_uow_factory_double(uow)

    recorder = _Recorder(commands=[])
    handler = CalendarEntryNotificationHandler(
        user_settings=_build_settings(rules=rules),
        uow_factory=uow_factory,
        repository_factory=_RepositoryFactory(ro_repos),
    )
    handler.send_push_notification_handler = recorder

    await handler.handle(CalendarEntryNotificationCommand())

    assert len(recorder.commands) == 1
    command = recorder.commands[0]
    assert command.triggered_by is not None
    assert command.triggered_by.startswith("calendar_entry_reminder:")
    assert command.message is not None
    assert "Team Sync" in command.message


@pytest.mark.asyncio
@freeze_time("2026-02-01 10:00:00")
async def test_calendar_entry_notifications_skip_when_not_going() -> None:
    now = datetime(2026, 2, 1, 10, 0, tzinfo=UTC)
    entry = _build_entry(
        now + timedelta(minutes=5),
        attendance_status=value_objects.CalendarEntryAttendanceStatus.NOT_GOING,
    )
    rules = [
        value_objects.CalendarEntryNotificationRule(
            channel=value_objects.CalendarEntryNotificationChannel.PUSH,
            minutes_before=5,
        ),
        value_objects.CalendarEntryNotificationRule(
            channel=value_objects.CalendarEntryNotificationChannel.PUSH,
            minutes_before=5,
        ),
        value_objects.CalendarEntryNotificationRule(
            channel=value_objects.CalendarEntryNotificationChannel.KIOSK_ALARM,
            minutes_before=5,
        ),
    ]

    calendar_entry_repo = create_calendar_entry_repo_double()
    _allow_calendar_entry_search(calendar_entry_repo, now.date(), entry)

    push_subscription_repo = create_push_subscription_repo_double()
    allow(push_subscription_repo).all.and_return(
        [
            PushSubscriptionEntity(
                endpoint="https://example.com/push/1",
                p256dh="p256dh",
                auth="auth",
            )
        ]
    )

    push_notification_repo = create_repo_double(
        PushNotificationRepositoryReadOnlyProtocol
    )
    allow(push_notification_repo).search.and_return([])

    day_repo = create_day_repo_double()
    allow(day_repo).get.and_raise(AssertionError("Day repo should not be used"))

    ro_repos = create_read_only_repos_double(
        calendar_entry_repo=calendar_entry_repo,
        push_subscription_repo=push_subscription_repo,
        push_notification_repo=push_notification_repo,
        day_repo=day_repo,
    )
    uow = create_uow_double()
    uow_factory = create_uow_factory_double(uow)

    recorder = _Recorder(commands=[])
    handler = CalendarEntryNotificationHandler(
        user_settings=_build_settings(rules=rules),
        uow_factory=uow_factory,
        repository_factory=_RepositoryFactory(ro_repos),
    )
    handler.send_push_notification_handler = recorder

    await handler.handle(CalendarEntryNotificationCommand())

    assert recorder.commands == []
    assert uow.added == []


@pytest.mark.asyncio
@freeze_time("2026-02-01 10:00:00")
async def test_calendar_entry_notifications_skip_when_missed() -> None:
    now = datetime(2026, 2, 1, 10, 0, tzinfo=UTC)
    entry = _build_entry(
        now + timedelta(minutes=5),
        attendance_status=value_objects.CalendarEntryAttendanceStatus.MISSED,
    )
    rules = [
        value_objects.CalendarEntryNotificationRule(
            channel=value_objects.CalendarEntryNotificationChannel.PUSH,
            minutes_before=5,
        ),
        value_objects.CalendarEntryNotificationRule(
            channel=value_objects.CalendarEntryNotificationChannel.PUSH,
            minutes_before=5,
        ),
        value_objects.CalendarEntryNotificationRule(
            channel=value_objects.CalendarEntryNotificationChannel.KIOSK_ALARM,
            minutes_before=5,
        ),
    ]

    calendar_entry_repo = create_calendar_entry_repo_double()
    _allow_calendar_entry_search(calendar_entry_repo, now.date(), entry)

    push_subscription_repo = create_push_subscription_repo_double()
    allow(push_subscription_repo).all.and_return(
        [
            PushSubscriptionEntity(
                endpoint="https://example.com/push/1",
                p256dh="p256dh",
                auth="auth",
            )
        ]
    )

    push_notification_repo = create_repo_double(
        PushNotificationRepositoryReadOnlyProtocol
    )
    allow(push_notification_repo).search.and_return([])

    day_repo = create_day_repo_double()
    allow(day_repo).get.and_raise(AssertionError("Day repo should not be used"))

    ro_repos = create_read_only_repos_double(
        calendar_entry_repo=calendar_entry_repo,
        push_subscription_repo=push_subscription_repo,
        push_notification_repo=push_notification_repo,
        day_repo=day_repo,
    )
    uow = create_uow_double()
    uow_factory = create_uow_factory_double(uow)

    recorder = _Recorder(commands=[])
    handler = CalendarEntryNotificationHandler(
        user_settings=_build_settings(rules=rules),
        uow_factory=uow_factory,
        repository_factory=_RepositoryFactory(ro_repos),
    )
    handler.send_push_notification_handler = recorder

    await handler.handle(CalendarEntryNotificationCommand())

    assert recorder.commands == []
    assert uow.added == []


@pytest.mark.asyncio
@freeze_time("2026-02-01 10:00:00")
async def test_calendar_entry_push_dedupes_on_triggered_by() -> None:
    now = datetime(2026, 2, 1, 10, 0, tzinfo=UTC)
    entry = _build_entry(now + timedelta(minutes=5))
    rules = [
        value_objects.CalendarEntryNotificationRule(
            channel=value_objects.CalendarEntryNotificationChannel.PUSH,
            minutes_before=5,
        )
    ]

    calendar_entry_repo = create_calendar_entry_repo_double()
    _allow_calendar_entry_search(calendar_entry_repo, now.date(), entry)

    push_notification_repo = create_repo_double(
        PushNotificationRepositoryReadOnlyProtocol
    )
    allow(push_notification_repo).search.and_return(
        [
            PushNotificationEntity(
                push_subscription_ids=[],
                content="{}",
                status="success",
                triggered_by="existing",
            )
        ]
    )

    ro_repos = create_read_only_repos_double(
        calendar_entry_repo=calendar_entry_repo,
        push_notification_repo=push_notification_repo,
    )
    uow_factory = create_uow_factory_double(create_uow_double())

    recorder = _Recorder(commands=[])
    handler = CalendarEntryNotificationHandler(
        user_settings=_build_settings(rules=rules),
        uow_factory=uow_factory,
        repository_factory=_RepositoryFactory(ro_repos),
    )
    handler.send_push_notification_handler = recorder

    await handler.handle(CalendarEntryNotificationCommand())

    assert recorder.commands == []


@pytest.mark.asyncio
@freeze_time("2026-02-01 10:00:00")
async def test_calendar_entry_alarm_rings_as_one_of_the_days_own() -> None:
    now = datetime(2026, 2, 1, 10, 0, tzinfo=UTC)
    entry = _build_entry(now)
    rules = [
        value_objects.CalendarEntryNotificationRule(
            channel=value_objects.CalendarEntryNotificationChannel.KIOSK_ALARM,
            minutes_before=0,
        )
    ]

    calendar_entry_repo = create_calendar_entry_repo_double()
    _allow_calendar_entry_search(calendar_entry_repo, now.date(), entry)

    template = DayTemplateEntity(slug="default")
    day = DayEntity.create_for_date(now.date(), template)

    day_repo = create_day_repo_double()
    allow(day_repo).get.with_args(day.id).and_return(day)

    ro_repos = create_read_only_repos_double(
        calendar_entry_repo=calendar_entry_repo,
        day_repo=day_repo,
    )
    uow = create_uow_double(day_repo=day_repo)
    uow_factory = create_uow_factory_double(uow)

    handler = CalendarEntryNotificationHandler(
        user_settings=_build_settings(rules=rules),
        uow_factory=uow_factory,
        repository_factory=_RepositoryFactory(ro_repos),
    )
    handler.send_push_notification_handler = _Recorder(commands=[])

    await handler.handle(CalendarEntryNotificationCommand())

    [alarm] = day.alarms
    assert alarm.name == "Calendar reminder: Team Sync"
    assert alarm.type == value_objects.AlarmType.KIOSK
    assert alarm.status == value_objects.AlarmStatus.TRIGGERED
    assert alarm.datetime == now
    [event] = [
        event
        for event in uow.added[0].collect_events()
        if isinstance(event, AlarmTriggeredEvent)
    ]

    expected_alarm_id = uuid5(
        NAMESPACE_DNS,
        f"{entry.id}:{entry.starts_at.isoformat()}:0:"
        f"{value_objects.CalendarEntryNotificationChannel.KIOSK_ALARM.value}",
    )
    assert event.alarm_id == alarm.id == expected_alarm_id

    # Dealt with, and still within the minute.
    day.update_alarm_status(alarm.id, value_objects.AlarmStatus.CANCELLED)
    await handler.handle(CalendarEntryNotificationCommand())

    assert [alarm.status for alarm in day.alarms] == [
        value_objects.AlarmStatus.CANCELLED
    ]


@pytest.mark.asyncio
@pytest.mark.parametrize(("hours", "rings"), [(1, True), (24, False)])
@freeze_time("2026-02-02 00:00:00")
async def test_nothing_rings_at_midnight_for_what_takes_all_day(
    hours: int, rings: bool
) -> None:
    now = datetime(2026, 2, 2, 0, 0, tzinfo=UTC)
    entry = _build_entry(now)
    entry.ends_at = now + timedelta(hours=hours)
    # It's still the day before, until 3:00am.
    day = DayEntity.create_for_date(
        dt_date(2026, 2, 1), DayTemplateEntity(slug="default")
    )
    calendar_entry_repo = create_calendar_entry_repo_double()
    _allow_calendar_entry_search(calendar_entry_repo, day.date, entry)
    day_repo = create_day_repo_double()
    allow(day_repo).get.with_args(day.id).and_return(day)
    ro_repos = create_read_only_repos_double(
        calendar_entry_repo=calendar_entry_repo, day_repo=day_repo
    )
    handler = CalendarEntryNotificationHandler(
        user_settings=_build_settings(
            rules=[
                value_objects.CalendarEntryNotificationRule(
                    channel=value_objects.CalendarEntryNotificationChannel.KIOSK_ALARM
                )
            ]
        ),
        uow_factory=create_uow_factory_double(create_uow_double(day_repo=day_repo)),
        repository_factory=_RepositoryFactory(ro_repos),
    )

    await handler.handle(CalendarEntryNotificationCommand())

    assert bool(day.alarms) is rings

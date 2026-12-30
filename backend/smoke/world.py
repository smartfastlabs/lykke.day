"""What a flow can set up, change from outside, and look at afterwards.

seed(), check() and events all get a World. Times such as "10:00" are in the flow's own
timezone, on the day it starts, or `day` days later.
"""

import base64
import json
import os
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import date, datetime, time, timedelta
from typing import Any

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat

from lykke.application.commands.auth import SetUpOwnerCommand, SetUpOwnerHandler
from lykke.application.commands.calendar import (
    SyncAllCalendarsCommand,
    SyncAllCalendarsHandler,
)
from lykke.application.commands.day import (
    ScheduleDayCommand,
    ScheduleDayHandler,
    UpdateAlarmStatusCommand,
    UpdateAlarmStatusHandler,
)
from lykke.application.commands.task import (
    RecordTaskActionCommand,
    RecordTaskActionHandler,
)
from lykke.application.commands.user import UpdateUserCommand, UpdateUserHandler
from lykke.core.utils.device_tokens import generate_device_token, hash_device_token
from lykke.domain import value_objects
from lykke.domain.entities import (
    AuthTokenEntity,
    CalendarEntity,
    CalendarEntryEntity,
    DayEntity,
    DayTemplateEntity,
    DeviceSessionEntity,
    PushNotificationEntity,
    PushSubscriptionEntity,
    RoutineDefinitionEntity,
    TaskDefinitionEntity,
    TaskEntity,
    UserEntity,
)
from lykke.infrastructure.gateways import InMemoryPubSubGateway, google
from lykke.infrastructure.repositories import (
    AuthTokenRepository,
    CalendarEntryRepository,
    CalendarRepository,
    DayRepository,
    DayTemplateRepository,
    DeviceSessionRepository,
    PushNotificationRepository,
    PushSubscriptionRepository,
    RoutineDefinitionRepository,
    TaskDefinitionRepository,
    TaskRepository,
)
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory
from tests.support.fake_google_calendar import FakeGoogleCalendar


@dataclass(frozen=True)
class SeedTask:
    """A task in a routine, that can be done from `after` until `by`."""

    name: str
    after: str | None = None
    by: str | None = None


class _Google:
    """Stands in for Google's API client, with a separate fake for every calendar."""

    def __init__(self) -> None:
        self.calendars: dict[str, FakeGoogleCalendar] = {}

    def events(self) -> _Google:
        return self

    def list(self, **params: Any) -> Any:
        return self.calendars[params["calendarId"]].list(**params)

    def get(self, **params: Any) -> Any:
        return self.calendars[params["calendarId"]].get(**params)


@dataclass(frozen=True)
class GoogleCalendar:
    """A calendar as its owner uses it in Google. Lykke hears about it when it syncs."""

    world: World
    fake: FakeGoogleCalendar

    def meeting(self, name: str, at: str, *, day: int = 0) -> None:
        """Add an hour long meeting."""
        self.fake.add(self._event_id(name), name, self.world.at(at, day=day))

    def move(self, name: str, to: str, *, day: int = 0) -> None:
        self.fake.move(self._event_id(name), self.world.at(to, day=day))

    def cancel(self, name: str) -> None:
        self.fake.cancel(self._event_id(name))

    @staticmethod
    def _event_id(name: str) -> str:
        return name.lower().replace(" ", "")


class World:
    """The owner and their data."""

    def __init__(self, starts_at: datetime, user: UserEntity) -> None:
        self.starts_at = starts_at
        self.user = user
        self._google = _Google()
        google.build = lambda *_args, **_kwargs: self._google

    @classmethod
    async def create(cls, starts_at: datetime) -> World:
        """Set Lykke up for a new owner, as `make setup` does."""
        identity_access = UnauthenticatedIdentityAccess()
        await SetUpOwnerHandler(
            identity_access=identity_access,
            uow_factory=SqlAlchemyUnitOfWorkFactory(
                pubsub_gateway=InMemoryPubSubGateway()
            ),
        ).handle(SetUpOwnerCommand(name="Sam"))
        [owner] = await identity_access.list_active_users()
        world = cls(starts_at, owner)
        world.user = (
            await world._handlers()
            .create(UpdateUserHandler)
            .handle(
                UpdateUserCommand(
                    update_data=value_objects.UserUpdateObject(
                        settings_update=value_objects.UserSettingUpdate.from_dict(
                            {"timezone": str(starts_at.tzinfo)}
                        )
                    )
                )
            )
        )
        return world

    def _handlers(self) -> CommandHandlerFactory:
        # Like the command line, this isn't connected to open apps.
        return CommandHandlerFactory(
            user=self.user,
            ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
            uow_factory=SqlAlchemyUnitOfWorkFactory(
                pubsub_gateway=InMemoryPubSubGateway()
            ),
        )

    def date(self, day: int = 0) -> date:
        return self.starts_at.date() + timedelta(days=day)

    def at(self, clock: str, *, day: int = 0) -> datetime:
        return datetime.combine(
            self.date(day), time.fromisoformat(clock), tzinfo=self.starts_at.tzinfo
        )

    def local_time(self, moment: datetime) -> str:
        return f"{moment.astimezone(self.starts_at.tzinfo):%H:%M}"

    # Setting up

    async def alarm(self, name: str, at: str) -> None:
        """Add an alarm to every day."""
        repo = DayTemplateRepository(user=self.user)
        template_id = DayTemplateEntity.id_from_slug_and_user("default", self.user.id)
        template = await repo.get(template_id)
        alarm = value_objects.Alarm(
            name=name,
            time=time.fromisoformat(at),
            type=value_objects.AlarmType.GENERIC,
        )
        await repo.put(template.clone(alarms=[*template.alarms, alarm]))

    async def routine(self, name: str, tasks: Iterable[SeedTask]) -> None:
        """Add a routine to every day."""
        routine_tasks = []
        for task in tasks:
            definition = await TaskDefinitionRepository(user=self.user).put(
                TaskDefinitionEntity(
                    user_id=self.user.id,
                    name=task.name,
                    description="",
                    type=value_objects.TaskType.CHORE,
                )
            )
            routine_tasks.append(
                value_objects.RoutineDefinitionTask(
                    task_definition_id=definition.id,
                    name=task.name,
                    time_window=(
                        value_objects.TimeWindow(
                            available_time=(
                                time.fromisoformat(task.after) if task.after else None
                            ),
                            end_time=time.fromisoformat(task.by) if task.by else None,
                        )
                        if task.after or task.by
                        else None
                    ),
                )
            )
        await RoutineDefinitionRepository(user=self.user).put(
            RoutineDefinitionEntity(
                user_id=self.user.id,
                name=name,
                category=value_objects.TaskCategory.HOUSE,
                routine_definition_schedule=value_objects.RecurrenceSchedule(
                    frequency=value_objects.TaskFrequency.DAILY
                ),
                tasks=routine_tasks,
            )
        )

    async def calendar(self, name: str) -> GoogleCalendar:
        """Connect a Google calendar. Get it again later by the same name."""
        platform_id = f"{name.lower()}@example.com"
        if platform_id not in self._google.calendars:
            token = await AuthTokenRepository(user=self.user).put(
                AuthTokenEntity(user_id=self.user.id, platform="google", token="fake")
            )
            await CalendarRepository(user=self.user).put(
                CalendarEntity(
                    user_id=self.user.id,
                    name=name,
                    platform="google",
                    platform_id=platform_id,
                    auth_token_id=token.id,
                    sync_enabled=True,
                )
            )
            self._google.calendars[platform_id] = FakeGoogleCalendar()
        return GoogleCalendar(self, self._google.calendars[platform_id])

    async def finish_setup(self, push_url: str) -> str:
        """Do the first sync, sign a device in for pushes and pages; return its token."""
        # Before there is a device to push to, or it would hear about every meeting.
        await (
            self._handlers()
            .create(SyncAllCalendarsHandler)
            .handle(SyncAllCalendarsCommand())
        )
        key = ec.generate_private_key(ec.SECP256R1()).public_key()
        await PushSubscriptionRepository(user=self.user).put(
            PushSubscriptionEntity(
                user_id=self.user.id,
                device_name="Phone",
                endpoint=push_url,
                p256dh=_encode(
                    key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
                ),
                auth=_encode(os.urandom(16)),
            )
        )
        token = generate_device_token()
        await DeviceSessionRepository(user=self.user).insert(
            DeviceSessionEntity(
                user_id=self.user.id, token_hash=hash_device_token(token), name="Phone"
            )
        )
        return token

    async def cancel_alarm(self, name: str) -> None:
        """Deal with today's alarm, for flows that start after it went off."""
        handlers = self._handlers()
        await handlers.create(ScheduleDayHandler).handle(
            ScheduleDayCommand(date=self.date())
        )
        alarm = await self.find_alarm(name)
        await handlers.create(UpdateAlarmStatusHandler).handle(
            UpdateAlarmStatusCommand(
                date=self.date(),
                alarm_id=alarm.id,
                status=value_objects.AlarmStatus.CANCELLED,
            )
        )

    # Changing things without the app that is open

    async def complete_task(self, name: str) -> None:
        """Complete one of today's tasks, as another device would."""
        task = await self.find_task(name)
        await (
            self._handlers()
            .create(RecordTaskActionHandler)
            .handle(
                RecordTaskActionCommand(
                    task_id=task.id,
                    action=value_objects.Action(type=value_objects.ActionType.COMPLETE),
                )
            )
        )

    # Looking at what was saved

    async def find_meeting(self, name: str) -> CalendarEntryEntity:
        entries = await CalendarEntryRepository(user=self.user).all()
        return _only(name, entries)

    async def find_task(self, name: str, *, day: int = 0) -> TaskEntity:
        query = value_objects.TaskQuery(date=self.date(day))
        return _only(name, await TaskRepository(user=self.user).search(query))

    async def find_alarm(self, name: str, *, day: int = 0) -> value_objects.Alarm:
        day_id = DayEntity.id_from_date_and_user(self.date(day), self.user.id)
        return _only(name, (await DayRepository(user=self.user).get(day_id)).alarms)

    async def pushes(self) -> list[PushNotificationEntity]:
        """Get every notification, oldest first."""
        pushes = await PushNotificationRepository(user=self.user).all()
        return sorted(pushes, key=lambda push: push.sent_at)

    async def reminder_times(self, meeting: str) -> list[str]:
        """Get when reminders for a meeting were delivered, such as ["09:50"]."""
        entry = await self.find_meeting(meeting)
        prefix = f"calendar_entry_reminder:{entry.id}:"
        return [
            self.local_time(push.sent_at)
            for push in await self.pushes()
            if (push.triggered_by or "").startswith(prefix) and push.status == "success"
        ]


def _only[T: Any](name: str, items: Iterable[T]) -> T:
    items = list(items)
    found = [item for item in items if item.name == name]
    assert (
        len(found) == 1
    ), f"Expected one {name!r}, found {len(found)} in {[item.name for item in items]}"
    return found[0]


def _encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def describe_push(push: PushNotificationEntity) -> str:
    """Describe a notification as its device shows it."""
    content = json.loads(push.content)
    return f"{content.get('title')} | {content.get('body')} ({push.status})"

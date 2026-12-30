"""What a flow can set up, change from outside, and look at afterwards.

seed(), check() and events all get a World. Times such as "10:00" are in the flow's own
timezone, on the day it starts, or `day` days later. As in Lykke, "01:00" is at the end of a day.
"""

import base64
import json
import os
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, time, timedelta
from typing import Any

from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.hazmat.primitives.serialization import Encoding, PublicFormat
from sqlalchemy import select
from starlette.datastructures import State

from lykke.application.commands.auth import SetUpCommand, SetUpHandler
from lykke.application.commands.calendar import (
    EnsureLykkeCalendarCommand,
    EnsureLykkeCalendarHandler,
)
from lykke.application.commands.calendar_entry import (
    UpdateCalendarEntryCommand,
    UpdateCalendarEntryHandler,
)
from lykke.application.commands.day import (
    AddAlarmToDayCommand,
    AddAlarmToDayHandler,
    ScheduleDayCommand,
    ScheduleDayHandler,
    UpdateAlarmStatusCommand,
    UpdateAlarmStatusHandler,
)
from lykke.application.commands.task import (
    CreateAdhocTaskCommand,
    CreateAdhocTaskHandler,
    RecordTaskActionCommand,
    RecordTaskActionHandler,
)
from lykke.core.utils.dates import DayClock
from lykke.core.utils.device_tokens import generate_device_token, hash_device_token
from lykke.domain import value_objects
from lykke.domain.entities import (
    CalendarEntryEntity,
    DayEntity,
    DayTemplateEntity,
    DeviceSessionEntity,
    FactoidEntity,
    PushNotificationEntity,
    PushSubscriptionEntity,
    RoutineDefinitionEntity,
    TacticEntity,
    TaskDefinitionEntity,
    TaskEntity,
    TimeBlockDefinitionEntity,
    TriggerEntity,
    UserCheckInEntity,
)
from lykke.infrastructure.database import get_engine
from lykke.infrastructure.database.tables import brain_dumps_tbl
from lykke.infrastructure.gateways import (
    InMemoryPubSubGateway,
    LoginCodeFile,
    UserSettingsFile,
)
from lykke.infrastructure.repositories import (
    BrainDumpRepository,
    CalendarEntryRepository,
    DayRepository,
    DayTemplateRepository,
    DeviceSessionRepository,
    FactoidRepository,
    PushNotificationRepository,
    PushSubscriptionRepository,
    RoutineDefinitionRepository,
    TacticRepository,
    TaskDefinitionRepository,
    TaskRepository,
    TimeBlockDefinitionRepository,
    TriggerRepository,
    UserCheckInRepository,
)
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory


@dataclass(frozen=True)
class SeedTask:
    """A task in a routine, that can be done from `after` until `by`."""

    name: str
    after: str | None = None
    by: str | None = None


class World:
    """The owner and their data."""

    def __init__(self, starts_at: datetime) -> None:
        self.starts_at = starts_at
        # What the running app uses, or None while it's stopped.
        self.app: State | None = None

    @classmethod
    async def create(cls, starts_at: datetime) -> World:
        """Set Lykke up for a new owner, as `make setup` does."""
        world = cls(starts_at)
        await world._handlers().create(SetUpHandler).handle(SetUpCommand(name="Sam"))
        world.user_settings(timezone=str(starts_at.tzinfo))
        return world

    def _handlers(self) -> CommandHandlerFactory:
        """Get handlers that act like another device, which open apps hear about."""
        return CommandHandlerFactory.load(
            ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
            uow_factory=SqlAlchemyUnitOfWorkFactory(
                pubsub_gateway=(
                    self.app.pubsub_gateway if self.app else InMemoryPubSubGateway()
                ),
                background=self.app.background if self.app else None,
            ),
        )

    @property
    def day_clock(self) -> DayClock:
        return self.user_settings().day_clock

    def date(self, day: int = 0) -> date:
        return self.day_clock.date_of(self.starts_at) + timedelta(days=day)

    def at(self, clock: str, *, day: int = 0) -> datetime:
        return self.day_clock.at(self.date(day), time.fromisoformat(clock))

    def local_time(self, moment: datetime) -> str:
        return f"{moment.astimezone(self.starts_at.tzinfo):%H:%M}"

    # Setting up

    async def alarm(self, name: str, at: str, *, url: str = "") -> None:
        """Add an alarm to every day."""
        repo = DayTemplateRepository()
        template_id = DayTemplateEntity.id_from_slug("default")
        template = await repo.get(template_id)
        alarm = value_objects.Alarm(
            name=name,
            time=time.fromisoformat(at),
            type=(
                value_objects.AlarmType.URL if url else value_objects.AlarmType.GENERIC
            ),
            url=url,
        )
        await repo.put(template.clone(alarms=[*template.alarms, alarm]))

    async def routine(
        self,
        name: str,
        tasks: Iterable[SeedTask],
        *,
        weekdays: list[value_objects.DayOfWeek] | None = None,
    ) -> None:
        """Add a routine to every day, or to some days of the week."""
        routine_tasks = []
        for task in tasks:
            definition = await TaskDefinitionRepository().put(
                TaskDefinitionEntity(
                    name=task.name,
                    description="",
                    type=value_objects.TaskType.CHORE,
                )
            )
            routine_tasks.append(
                value_objects.RoutineDefinitionTask(
                    task_definition_id=definition.id,
                    name=task.name,
                    time_window=_time_window(task.after, task.by),
                )
            )
        await RoutineDefinitionRepository().put(
            RoutineDefinitionEntity(
                name=name,
                category=value_objects.TaskCategory.HOUSE,
                routine_definition_schedule=value_objects.RecurrenceSchedule(
                    frequency=(
                        value_objects.TaskFrequency.CUSTOM_WEEKLY
                        if weekdays
                        else value_objects.TaskFrequency.DAILY
                    ),
                    weekdays=weekdays,
                ),
                tasks=routine_tasks,
            )
        )

    async def meeting(
        self, name: str, at: str, *, day: int = 0, minutes: int = 60
    ) -> None:
        """Add a meeting to Lykke's own calendar, without notifying anybody."""
        starts_at = self.at(at, day=day)
        await self._event(name, starts_at, starts_at + timedelta(minutes=minutes))

    async def all_day_event(self, name: str, *, day: int = 0) -> None:
        """Add something that takes all day, from midnight to midnight."""
        starts_at, ends_at = (
            datetime.combine(self.date(day + days), time(), self.starts_at.tzinfo)
            for days in (0, 1)
        )
        await self._event(name, starts_at, ends_at)

    async def _event(self, name: str, starts_at: datetime, ends_at: datetime) -> None:
        calendar = (
            await self._handlers()
            .create(EnsureLykkeCalendarHandler)
            .handle(EnsureLykkeCalendarCommand())
        )
        await CalendarEntryRepository().put(
            CalendarEntryEntity(
                calendar_id=calendar.id,
                name=name,
                platform="lykke",
                platform_id=f"{name} {starts_at.isoformat()}",
                status="confirmed",
                frequency=value_objects.TaskFrequency.ONCE,
                starts_at=starts_at,
                ends_at=ends_at,
                day_clock=self.day_clock,
            )
        )

    @staticmethod
    def user_settings(**changes: Any) -> value_objects.UserSettings:
        """Change settings, and return all of them."""
        store = UserSettingsFile()
        update = value_objects.UserSettingsUpdate.from_dict(changes)
        store.save(update.merge(store.get()))
        return store.get()

    async def finish_setup(self, push_url: str) -> str:
        """Sign a device in for pushes and pages, and return its token."""
        key = ec.generate_private_key(ec.SECP256R1()).public_key()
        await PushSubscriptionRepository().put(
            PushSubscriptionEntity(
                device_name="Phone",
                endpoint=push_url,
                p256dh=_encode(
                    key.public_bytes(Encoding.X962, PublicFormat.UncompressedPoint)
                ),
                auth=_encode(os.urandom(16)),
            )
        )
        token = generate_device_token()
        await DeviceSessionRepository().insert(
            DeviceSessionEntity(token_hash=hash_device_token(token), name="Phone")
        )
        return token

    async def task(
        self,
        name: str,
        *,
        after: str | None = None,
        by: str | None = None,
        is_reminder: bool = False,
    ) -> None:
        """Add a task or reminder just for today."""
        handlers = self._handlers()
        await handlers.create(ScheduleDayHandler).handle(
            ScheduleDayCommand(date=self.date())
        )
        await handlers.create(CreateAdhocTaskHandler).handle(
            CreateAdhocTaskCommand(
                scheduled_date=self.date(),
                name=name,
                category=value_objects.TaskCategory.PLANNING,
                type=(
                    value_objects.TaskType.REMINDER
                    if is_reminder
                    else value_objects.TaskType.ADHOC
                ),
                time_window=_time_window(after, by),
            )
        )

    async def add_alarm(self, name: str, at: str) -> None:
        """Add an alarm just for today."""
        await (
            self._handlers()
            .create(AddAlarmToDayHandler)
            .handle(
                AddAlarmToDayCommand(
                    date=self.date(),
                    name=name,
                    time=time.fromisoformat(at),
                    alarm_type=value_objects.AlarmType.GENERIC,
                )
            )
        )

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

    # Changing things from another device

    @staticmethod
    def make_login(code: str) -> None:
        """Do what `make login` does, with a code that the flow can say to type."""
        LoginCodeFile().save(value_objects.LoginCode.create(code, datetime.now(UTC)))

    async def complete_task(self, name: str) -> None:
        """Complete one of today's tasks."""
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

    async def move_meeting(self, name: str, at: str, *, day: int = 0) -> None:
        """Move a meeting, as its calendar would. It stays as long as it is."""
        meeting = await self.find_meeting(name)
        assert meeting.ends_at is not None
        starts_at = self.at(at, day=day)
        await (
            self._handlers()
            .create(UpdateCalendarEntryHandler)
            .handle(
                UpdateCalendarEntryCommand(
                    calendar_entry_id=meeting.id,
                    update_data=value_objects.CalendarEntryUpdateObject(
                        starts_at=starts_at,
                        ends_at=starts_at + (meeting.ends_at - meeting.starts_at),
                    ),
                )
            )
        )

    # Looking at what was saved

    async def meetings(self, *, day: int = 0) -> list[str]:
        """Get the names of a day's meetings, in order."""
        entries = await CalendarEntryRepository().search(
            value_objects.CalendarEntryQuery(date=self.date(day))
        )
        return [
            entry.name for entry in sorted(entries, key=lambda entry: entry.starts_at)
        ]

    async def find_meeting(self, name: str) -> CalendarEntryEntity:
        entries = await CalendarEntryRepository().all()
        return _only(name, entries)

    async def tasks(self, *, day: int = 0) -> list[TaskEntity]:
        query = value_objects.TaskQuery(date=self.date(day))
        return await TaskRepository().search(query)

    async def find_task(self, name: str, *, day: int = 0) -> TaskEntity:
        return _only(name, await self.tasks(day=day))

    async def find_day(self, *, day: int = 0) -> DayEntity:
        return await DayRepository().get(DayEntity.id_from_date(self.date(day)))

    async def find_alarm(self, name: str, *, day: int = 0) -> value_objects.Alarm:
        return _only(name, (await self.find_day(day=day)).alarms)

    async def brain_dumps(self, *, day: int = 0) -> dict[str, str]:
        """Get the status of a day's brain dumps, by their text."""
        query = value_objects.BrainDumpQuery(date=self.date(day))
        items = await BrainDumpRepository().search(query)
        return {item.text: item.status.value for item in items}

    async def encrypted_brain_dumps(self) -> list[str]:
        """Get what the database has for every brain dump."""
        async with get_engine().connect() as connection:
            return list(await connection.scalars(select(brain_dumps_tbl.c.text)))

    async def factoids(self) -> list[FactoidEntity]:
        return await FactoidRepository().all()

    async def tactics(self) -> list[TacticEntity]:
        return await TacticRepository().all()

    async def triggers(self) -> list[TriggerEntity]:
        return await TriggerRepository().all()

    async def time_blocks(self) -> list[TimeBlockDefinitionEntity]:
        return await TimeBlockDefinitionRepository().all()

    async def check_ins(self) -> list[UserCheckInEntity]:
        """Get every check-in, oldest first."""
        check_ins = await UserCheckInRepository().all()
        return sorted(check_ins, key=lambda check_in: check_in.checkin_at)

    @staticmethod
    def has_login_code() -> bool:
        return LoginCodeFile().get() is not None

    async def signed_in_devices(self) -> list[str]:
        return [device.name for device in await DeviceSessionRepository().all()]

    async def pushes(self) -> list[PushNotificationEntity]:
        """Get every notification, oldest first."""
        pushes = await PushNotificationRepository().all()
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


def _time_window(after: str | None, by: str | None) -> value_objects.TimeWindow | None:
    if after is None and by is None:
        return None
    return value_objects.TimeWindow(
        available_time=time.fromisoformat(after) if after else None,
        end_time=time.fromisoformat(by) if by else None,
    )


def _encode(value: bytes) -> str:
    return base64.urlsafe_b64encode(value).rstrip(b"=").decode()


def describe_push(push: PushNotificationEntity) -> str:
    """Describe a notification as its device shows it."""
    content = json.loads(push.content)
    return f"{content.get('title')} | {content.get('body')} ({push.status})"

"""Work that starts after a commit, with a new day or after a restart."""

from datetime import UTC, datetime, time, timedelta

import pytest

from lykke.application.background import run_after_commit
from lykke.application.commands.base import Command
from lykke.application.commands.brain_dump import ProcessBrainDumpCommand
from lykke.application.commands.day import (
    ScheduleDayCommand,
    ScheduleDayHandler,
    StartNewDayCommand,
    StartNewDayHandler,
    TriggerAlarmsCommand,
)
from lykke.application.commands.message import ProcessChatMessageCommand
from lykke.application.commands.timing_status import EvaluateTimingStatusCommand
from lykke.application.queries import (
    GetUnfinishedWorkHandler,
    GetUnfinishedWorkQuery,
)
from lykke.core.utils.dates import DayClock
from lykke.domain import value_objects
from lykke.domain.entities import (
    BrainDumpEntity,
    DayEntity,
    MessageEntity,
    RoutineDefinitionEntity,
    TaskEntity,
)
from lykke.presentation.background import Scheduler
from lykke.presentation.handler_factory import CommandHandlerFactory
from tests.support.background import RecordingBackground


@pytest.mark.asyncio
async def test_commands_wait_for_the_outer_unit_of_work(handlers, background) -> None:
    async with handlers.uow_factory.create():
        async with handlers.uow_factory.create():
            run_after_commit(StartNewDayCommand())
        assert background.commands == []
    assert background.commands == [StartNewDayCommand()]


@pytest.mark.asyncio
async def test_commands_are_dropped_when_nothing_was_saved(
    handlers, background
) -> None:
    with pytest.raises(ValueError, match="No"):
        async with handlers.uow_factory.create():
            run_after_commit(StartNewDayCommand())
            raise ValueError("No")
    assert background.commands == []


@pytest.mark.asyncio
async def test_a_new_day_is_announced_even_if_it_was_already_scheduled(
    handlers, pubsub, setup_day_templates, day_repo
) -> None:
    await setup_day_templates
    start = handlers.create(StartNewDayHandler)

    async with pubsub.subscribe("domain-events") as events:
        for _ in range(2):
            await start.handle(StartNewDayCommand())
            names = []
            while event := await events.get_message(timeout=0.05):
                names.append(event["event_type"].rsplit(".", 1)[-1])
            assert names.count("NewDayEvent") == 1

    [day] = await day_repo.all()
    assert day.date == DayClock().today()


@pytest.mark.asyncio
async def test_a_new_day_takes_over_what_was_snoozed_until_then(
    handlers, setup_day_templates, day_repo, task_repo, routine_definition_repo
) -> None:
    await setup_day_templates
    clock = DayClock()
    yesterday, today = clock.today() - timedelta(days=1), clock.today()
    tonight = clock.at(yesterday, time(1))
    this_morning = clock.at(today, time(6, 30))
    await handlers.create(ScheduleDayHandler).handle(ScheduleDayCommand(date=yesterday))
    day = await day_repo.get(DayEntity.id_from_date(yesterday))
    day.alarms = [
        value_objects.Alarm(
            name=name,
            time=time(6),
            datetime=clock.at(yesterday, time(6)),
            status=value_objects.AlarmStatus.SNOOZED,
            snoozed_until=snoozed_until,
        )
        for name, snoozed_until in (("Early", this_morning), ("Missed", tonight))
    ]
    await day_repo.put(day)
    routine = await routine_definition_repo.put(
        RoutineDefinitionEntity(
            name="Not today",
            category=value_objects.TaskCategory.HOUSE,
            routine_definition_schedule=value_objects.RecurrenceSchedule(
                frequency=value_objects.TaskFrequency.ONCE
            ),
        )
    )
    for name, snoozed_until, routine_definition_id in (
        ("Call mom", this_morning, None),
        ("Missed", tonight, None),
        ("From a routine", this_morning, routine.id),
    ):
        await task_repo.put(
            TaskEntity(
                scheduled_date=yesterday,
                name=name,
                status=value_objects.TaskStatus.SNOOZE,
                type=value_objects.TaskType.REMINDER,
                category=value_objects.TaskCategory.PLANNING,
                frequency=value_objects.TaskFrequency.ONCE,
                snoozed_until=snoozed_until,
                routine_definition_id=routine_definition_id,
            )
        )

    for _ in range(2):
        await handlers.create(StartNewDayHandler).handle(StartNewDayCommand())

    [alarm] = (await day_repo.get(DayEntity.id_from_date(today))).alarms
    assert (alarm.name, alarm.status) == ("Early", value_objects.AlarmStatus.SNOOZED)
    assert alarm.snoozed_until == this_morning
    [task] = await task_repo.search(value_objects.TaskQuery(date=today))
    assert (task.name, task.snoozed_until) == ("Call mom", this_morning)


@pytest.mark.asyncio
async def test_finds_messages_and_brain_dumps_that_were_cut_short(
    handlers, message_repo, brain_dump_repo
) -> None:
    today = DayClock().today()

    def message(role: str, **fields) -> MessageEntity:
        return MessageEntity(
            role=value_objects.MessageRole(role),
            type=(
                value_objects.MessageType.CHAT_INBOUND
                if role == "user"
                else value_objects.MessageType.CHAT_OUTBOUND
            ),
            content="Hello",
            **fields,
        )

    answered = message("user")
    unanswered = message("user")
    old = message("user", created_at=datetime.now(UTC) - timedelta(days=2))
    reply = message("assistant", meta={"in_reply_to_message_id": str(answered.id)})
    for item in (answered, unanswered, old, reply):
        await message_repo.put(item)
    waiting = BrainDumpEntity(date=today, text="Call mom")
    done = BrainDumpEntity(
        date=today,
        text="Done",
        status=value_objects.BrainDumpStatus.COMPLETE,
    )
    for item in (waiting, done):
        await brain_dump_repo.put(item)

    unfinished = await handlers.query_factory.create(GetUnfinishedWorkHandler).handle(
        GetUnfinishedWorkQuery()
    )

    assert [message.id for message in unfinished.messages] == [unanswered.id]
    assert [item.id for item in unfinished.brain_dumps] == [waiting.id]


class _Runner(RecordingBackground):
    """Has the real handlers, but only remembers what it's told to start."""

    def __init__(
        self,
        handlers: CommandHandlerFactory | None,
        running: tuple[type[Command], ...] = (),
    ) -> None:
        super().__init__()
        self._handlers = handlers
        self._running = running

    def get_handlers(self) -> CommandHandlerFactory | None:
        return self._handlers

    def is_running(self, command_type: type[Command]) -> bool:
        return command_type in self._running


@pytest.mark.asyncio
async def test_after_a_restart_the_day_and_unfinished_work_start(
    handlers, message_repo, brain_dump_repo
) -> None:
    message = await message_repo.put(
        MessageEntity(
            role=value_objects.MessageRole.USER,
            type=value_objects.MessageType.CHAT_INBOUND,
            content="Hello",
        )
    )
    item = await brain_dump_repo.put(
        BrainDumpEntity(date=DayClock().today(), text="Call mom")
    )
    runner = _Runner(handlers)

    assert await Scheduler(runner)._look(None, datetime.now(UTC))

    assert runner.commands == [
        StartNewDayCommand(),
        ProcessChatMessageCommand(message_id=message.id),
        ProcessBrainDumpCommand(date=item.date, item_id=item.id),
    ]


@pytest.mark.asyncio
async def test_what_is_still_running_is_not_started_again(handlers) -> None:
    since = DayClock().at(DayClock().today(), time(10))
    runner = _Runner(handlers, running=(TriggerAlarmsCommand,))

    assert await Scheduler(runner)._look(since, since + timedelta(minutes=1))

    started = {type(command) for command in runner.commands}
    assert EvaluateTimingStatusCommand in started
    assert TriggerAlarmsCommand not in started


@pytest.mark.asyncio
async def test_nothing_starts_before_lykke_is_set_up() -> None:
    runner = _Runner(None)

    assert not await Scheduler(runner)._look(None, datetime.now(UTC))

    assert runner.commands == []

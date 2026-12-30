"""Telling open apps that tasks and routines became due, without anyone doing something."""

from dataclasses import replace
from datetime import date, datetime, time
from zoneinfo import ZoneInfo

import pytest
from freezegun import freeze_time

from lykke.application.commands.day import ScheduleDayCommand, ScheduleDayHandler
from lykke.application.commands.task import (
    RecordTaskActionCommand,
    RecordTaskActionHandler,
)
from lykke.application.commands.timing_status import (
    EvaluateTimingStatusCommand,
    EvaluateTimingStatusHandler,
)
from lykke.domain.entities import (
    RoutineDefinitionEntity,
    TaskDefinitionEntity,
    TaskEntity,
)
from lykke.domain.value_objects import (
    Action,
    ActionType,
    RecurrenceSchedule,
    RoutineDefinitionTask,
    TaskCategory,
    TaskFrequency,
    TaskQuery,
    TaskStatus,
    TaskType,
    TimeWindow,
    UserSettings,
)

_TODAY = date(2026, 3, 10)
_CHICAGO = ZoneInfo("America/Chicago")


def _at(hour: int, minute: int) -> datetime:
    return datetime(2026, 3, 10, hour, minute, tzinfo=_CHICAGO)


@pytest.fixture
def user_settings(user_settings: UserSettings) -> UserSettings:
    return replace(user_settings, timezone=_CHICAGO.key)


@pytest.fixture
async def _morning(
    handlers, setup_day_templates, task_definition_repo, routine_definition_repo
) -> None:
    """A routine with one task, which can be done from 9:00."""
    await setup_day_templates
    definition = await task_definition_repo.put(
        TaskDefinitionEntity(name="Stretch", description="", type=TaskType.CHORE)
    )
    await routine_definition_repo.put(
        RoutineDefinitionEntity(
            name="Morning",
            category=TaskCategory.HOUSE,
            routine_definition_schedule=RecurrenceSchedule(
                frequency=TaskFrequency.DAILY
            ),
            tasks=[
                RoutineDefinitionTask(
                    task_definition_id=definition.id,
                    name="Stretch",
                    time_window=TimeWindow(available_time=time(9)),
                )
            ],
        )
    )
    await handlers.create(ScheduleDayHandler).handle(ScheduleDayCommand(date=_TODAY))


async def _changes(events) -> dict[str, tuple[str, str]]:
    """Get what changed since the last time, from and to."""
    changes = {}
    while event := await events.get_message(timeout=0.05):
        name = event["event_type"].rsplit(".", 1)[-1]
        if name.endswith("TimingStatusChangedEvent"):
            data = event["event_data"]
            assert name not in changes, "The same thing was told twice"
            changes[name] = (data["old_timing_status"], data["new_timing_status"])
    return changes


@pytest.mark.asyncio
async def test_what_became_available_is_told_once(handlers, pubsub, _morning) -> None:
    await _morning
    evaluate = handlers.create(EvaluateTimingStatusHandler)

    async with pubsub.subscribe("domain-events") as events:
        with freeze_time(_at(9, 0), real_asyncio=True):
            await evaluate.handle(EvaluateTimingStatusCommand(since=_at(8, 59)))
        changes = await _changes(events)
        assert set(changes) == {
            "TaskTimingStatusChangedEvent",
            "RoutineTimingStatusChangedEvent",
        }
        assert {after for _, after in changes.values()} == {"available"}

        # By default it looks a minute back, and nothing changed since.
        with freeze_time(_at(9, 5), real_asyncio=True):
            await evaluate.handle(EvaluateTimingStatusCommand())
        assert await _changes(events) == {}


@pytest.mark.asyncio
async def test_tasks_without_a_routine_count_too(
    handlers, pubsub, setup_day_templates, task_repo
) -> None:
    await setup_day_templates
    await handlers.create(ScheduleDayHandler).handle(ScheduleDayCommand(date=_TODAY))
    await task_repo.put(
        TaskEntity(
            scheduled_date=_TODAY,
            name="Call the bank",
            status=TaskStatus.NOT_STARTED,
            type=TaskType.ADHOC,
            category=TaskCategory.ADMIN,
            frequency=TaskFrequency.ONCE,
            time_window=TimeWindow(available_time=time(9)),
        )
    )

    async with pubsub.subscribe("domain-events") as events:
        with freeze_time(_at(9, 0), real_asyncio=True):
            await handlers.create(EvaluateTimingStatusHandler).handle(
                EvaluateTimingStatusCommand(since=_at(8, 59))
            )
        assert set(await _changes(events)) == {"TaskTimingStatusChangedEvent"}


@pytest.mark.asyncio
async def test_a_routine_is_over_when_its_last_task_is_done(
    handlers, pubsub, task_repo, _morning
) -> None:
    await _morning
    [task] = await task_repo.search(TaskQuery(date=_TODAY))

    async with pubsub.subscribe("domain-events") as events:
        with freeze_time(_at(9, 5), real_asyncio=True):
            await handlers.create(RecordTaskActionHandler).handle(
                RecordTaskActionCommand(
                    task_id=task.id, action=Action(type=ActionType.COMPLETE)
                )
            )
        changes = await _changes(events)

    assert changes["RoutineTimingStatusChangedEvent"] == ("available", "hidden")

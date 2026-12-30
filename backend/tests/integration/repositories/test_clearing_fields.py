"""Tests that a field emptied on an entity is also emptied in the database.

put() only updates the columns in the row, so a repository that leaves out empty values
would keep the old ones.
"""

from collections.abc import Callable
from datetime import UTC, date, datetime, time
from typing import Any
from uuid import UUID, uuid4

import pytest

from lykke.domain import value_objects
from lykke.domain.entities import (
    AuthTokenEntity,
    CalendarEntryEntity,
    DayEntity,
    DayTemplateEntity,
    RoutineDefinitionEntity,
    RoutineEntity,
    TaskEntity,
    UserEntity,
)
from lykke.infrastructure.repositories import (
    AuthTokenRepository,
    CalendarEntryRepository,
    DayRepository,
    RoutineDefinitionRepository,
    RoutineRepository,
    TaskRepository,
)

TODAY = date(2026, 3, 9)
WINDOW = value_objects.TimeWindow(start_time=time(9))
TIME_BLOCK = value_objects.DayTimeBlock(
    time_block_definition_id=uuid4(),
    start_time=time(9),
    end_time=time(12),
    name="Deep work",
    type=value_objects.TimeBlockType.WORK,
    category=value_objects.TimeBlockCategory.WORK,
)
ACTION = value_objects.Action(type=value_objects.ActionType.PUNT)


def auth_token(user_id: UUID) -> AuthTokenEntity:
    return AuthTokenEntity(
        user_id=user_id, platform="google", token="token", scopes=["calendar"]
    )


def calendar_entry(user_id: UUID) -> CalendarEntryEntity:
    return CalendarEntryEntity(
        user_id=user_id,
        name="Standup",
        calendar_id=uuid4(),
        platform_id=str(uuid4()),
        platform="google",
        status="confirmed",
        starts_at=datetime(2026, 3, 9, 9, tzinfo=UTC),
        frequency=value_objects.TaskFrequency.ONCE,
        category=value_objects.EventCategory.WORK,
        actions=[ACTION],
    )


def day(user_id: UUID) -> DayEntity:
    return DayEntity(
        user_id=user_id,
        date=TODAY,
        tags=[value_objects.DayTag.WORKDAY],
        template=DayTemplateEntity(user_id=user_id, slug="default"),
        time_blocks=[TIME_BLOCK],
        active_time_block_id=TIME_BLOCK.time_block_definition_id,
    )


def routine(user_id: UUID) -> RoutineEntity:
    return RoutineEntity(
        user_id=user_id,
        date=TODAY,
        routine_definition_id=uuid4(),
        name="Morning",
        category=value_objects.TaskCategory.HOUSE,
        time_window=WINDOW,
    )


def routine_definition(user_id: UUID) -> RoutineDefinitionEntity:
    return RoutineDefinitionEntity(
        user_id=user_id,
        name="Morning",
        category=value_objects.TaskCategory.HOUSE,
        description="",
        routine_definition_schedule=value_objects.RecurrenceSchedule(
            frequency=value_objects.TaskFrequency.DAILY
        ),
        time_window=WINDOW,
        tasks=[value_objects.RoutineDefinitionTask(task_definition_id=uuid4())],
    )


def task(user_id: UUID) -> TaskEntity:
    return TaskEntity(
        user_id=user_id,
        scheduled_date=TODAY,
        name="Dishes",
        status=value_objects.TaskStatus.READY,
        type=value_objects.TaskType.CHORE,
        category=value_objects.TaskCategory.HOUSE,
        frequency=value_objects.TaskFrequency.ONCE,
        time_window=WINDOW,
        tags=[value_objects.TaskTag.URGENT],
        actions=[ACTION],
    )


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("repository", "build", "field", "empty"),
    [
        (AuthTokenRepository, auth_token, "scopes", None),
        (CalendarEntryRepository, calendar_entry, "actions", []),
        (CalendarEntryRepository, calendar_entry, "category", None),
        (DayRepository, day, "tags", []),
        (DayRepository, day, "template", None),
        (DayRepository, day, "time_blocks", []),
        (DayRepository, day, "active_time_block_id", None),
        (RoutineRepository, routine, "time_window", None),
        (RoutineDefinitionRepository, routine_definition, "tasks", []),
        (RoutineDefinitionRepository, routine_definition, "time_window", None),
        (TaskRepository, task, "actions", []),
        (TaskRepository, task, "tags", []),
        (TaskRepository, task, "time_window", None),
    ],
)
async def test_put_clears_the_field(
    test_user: UserEntity,
    repository: Callable[..., Any],
    build: Callable[[UUID], Any],
    field: str,
    empty: object,
    create_calendar: Callable[..., Any],
    routine_definition_repo: RoutineDefinitionRepository,
) -> None:
    repo = repository(user=test_user)
    entity = build(test_user.id)
    if isinstance(entity, CalendarEntryEntity):
        entity.calendar_id = (await create_calendar(user_id=test_user.id)).id
    if isinstance(entity, RoutineEntity):
        definition = await routine_definition_repo.put(routine_definition(test_user.id))
        entity.routine_definition_id = definition.id
    await repo.put(entity)
    assert getattr(await repo.get(entity.id), field)

    setattr(entity, field, empty)
    await repo.put(entity)

    assert getattr(await repo.get(entity.id), field) == empty


@pytest.mark.asyncio
async def test_a_day_keeps_its_time_blocks(test_user: UserEntity) -> None:
    repo = DayRepository(user=test_user)
    saved = await repo.put(day(test_user.id))

    assert (await repo.get(saved.id)).time_blocks == [TIME_BLOCK]


@pytest.mark.asyncio
async def test_days_can_be_searched_by_date(test_user: UserEntity) -> None:
    repo = DayRepository(user=test_user)
    today = await repo.put(day(test_user.id))
    await repo.put(DayEntity(user_id=test_user.id, date=date(2026, 3, 10)))

    found = await repo.search(value_objects.DayQuery(date=TODAY))

    assert [item.id for item in found] == [today.id]

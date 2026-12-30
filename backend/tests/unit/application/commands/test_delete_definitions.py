"""Unit tests for deleting what days are planned from."""

from datetime import time

import pytest
from dobles import allow

from lykke.application.commands.task_definition import (
    DeleteTaskDefinitionCommand,
    DeleteTaskDefinitionHandler,
)
from lykke.application.commands.time_block_definition import (
    DeleteTimeBlockDefinitionCommand,
    DeleteTimeBlockDefinitionHandler,
)
from lykke.core.exceptions import BadRequestError
from lykke.domain import value_objects
from lykke.domain.entities import (
    DayTemplateEntity,
    RoutineDefinitionEntity,
    TaskDefinitionEntity,
    TimeBlockDefinitionEntity,
)
from tests.support.dobles import (
    create_day_template_repo_double,
    create_read_only_repos_double,
    create_routine_definition_repo_double,
    create_task_definition_repo_double,
    create_time_block_definition_repo_double,
    create_uow_double,
    create_uow_factory_double,
)

STRETCH = TaskDefinitionEntity(
    name="Stretch", description="", type=value_objects.TaskType.CHORE
)
READING = TimeBlockDefinitionEntity(
    name="Reading",
    description="",
    type=value_objects.TimeBlockType.OTHER,
    category=value_objects.TimeBlockCategory.HOBBY,
)


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self) -> object:
        return self._ro_repos


def _make(handler_class, **repos):
    return handler_class(
        user_settings=value_objects.UserSettings(name="Test"),
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(create_read_only_repos_double(**repos)),
    )


@pytest.mark.asyncio
async def test_a_task_in_a_routine_cannot_be_deleted() -> None:
    task_definition_repo = create_task_definition_repo_double()
    allow(task_definition_repo).get.and_return(STRETCH)
    routine_definition_repo = create_routine_definition_repo_double()
    routine = RoutineDefinitionEntity(
        name="Morning",
        category=value_objects.TaskCategory.HYGIENE,
        routine_definition_schedule=value_objects.RecurrenceSchedule(
            frequency=value_objects.TaskFrequency.DAILY
        ),
        tasks=[value_objects.RoutineDefinitionTask(task_definition_id=STRETCH.id)],
    )
    allow(routine_definition_repo).all.and_return([routine])
    handler = _make(
        DeleteTaskDefinitionHandler,
        task_definition_repo=task_definition_repo,
        routine_definition_repo=routine_definition_repo,
    )

    with pytest.raises(BadRequestError, match="This task is used in Morning"):
        await handler.handle(DeleteTaskDefinitionCommand(STRETCH.id))


@pytest.mark.asyncio
async def test_a_time_block_in_a_template_cannot_be_deleted() -> None:
    time_block_repo = create_time_block_definition_repo_double()
    allow(time_block_repo).get.and_return(READING)
    day_template_repo = create_day_template_repo_double()
    template = DayTemplateEntity(
        slug="weekend",
        time_blocks=[
            value_objects.DayTemplateTimeBlock(
                time_block_definition_id=READING.id,
                start_time=time(20),
                end_time=time(21),
                name="Reading",
            )
        ],
    )
    allow(day_template_repo).all.and_return([template])
    handler = _make(
        DeleteTimeBlockDefinitionHandler,
        time_block_definition_repo=time_block_repo,
        day_template_repo=day_template_repo,
    )

    with pytest.raises(BadRequestError, match="This time block is used in weekend"):
        await handler.handle(DeleteTimeBlockDefinitionCommand(READING.id))

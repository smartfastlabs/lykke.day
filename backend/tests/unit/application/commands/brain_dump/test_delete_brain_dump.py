"""Unit tests for DeleteBrainDumpHandler."""

from datetime import date as dt_date

import pytest
from dobles import allow

from lykke.application.commands.brain_dump import (
    DeleteBrainDumpCommand,
    DeleteBrainDumpHandler,
)
from lykke.core.exceptions import DomainError
from lykke.domain.entities import BrainDumpEntity
from lykke.domain.events.day_events import BrainDumpRemovedEvent
from lykke.domain.value_objects import UserSettings
from tests.support.dobles import (
    create_brain_dump_repo_double,
    create_read_only_repos_double,
    create_uow_double,
    create_uow_factory_double,
)


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self) -> object:
        return self._ro_repos


@pytest.mark.asyncio
async def test_delete_brain_dump_removes_item():
    item_date = dt_date(2025, 11, 27)
    item = BrainDumpEntity(
        date=item_date,
        text="Call mom",
    )

    brain_dump_repo = create_brain_dump_repo_double()
    allow(brain_dump_repo).get.and_return(item)

    ro_repos = create_read_only_repos_double(brain_dump_repo=brain_dump_repo)
    uow = create_uow_double(brain_dump_repo=brain_dump_repo)
    uow_factory = create_uow_factory_double(uow)
    user_settings = UserSettings(name="Test")
    handler = DeleteBrainDumpHandler(
        user_settings=user_settings,
        uow_factory=uow_factory,
        repository_factory=_RepositoryFactory(ro_repos),
    )

    await handler.handle(DeleteBrainDumpCommand(date=item_date, item_id=item.id))

    assert len(uow.deleted) == 1
    events = uow.deleted[0].collect_events()
    assert any(isinstance(event, BrainDumpRemovedEvent) for event in events)


@pytest.mark.asyncio
async def test_delete_brain_dump_wrong_date():
    item = BrainDumpEntity(
        date=dt_date(2025, 11, 27),
        text="Call mom",
    )

    brain_dump_repo = create_brain_dump_repo_double()
    allow(brain_dump_repo).get.and_return(item)

    ro_repos = create_read_only_repos_double(brain_dump_repo=brain_dump_repo)
    uow = create_uow_double(brain_dump_repo=brain_dump_repo)
    uow_factory = create_uow_factory_double(uow)
    user_settings = UserSettings(name="Test")
    handler = DeleteBrainDumpHandler(
        user_settings=user_settings,
        uow_factory=uow_factory,
        repository_factory=_RepositoryFactory(ro_repos),
    )

    with pytest.raises(DomainError, match="not found"):
        await handler.handle(
            DeleteBrainDumpCommand(
                date=dt_date(2025, 11, 28),
                item_id=item.id,
            )
        )

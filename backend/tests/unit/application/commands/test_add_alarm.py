"""Unit tests for AddAlarmToDayHandler."""

from datetime import UTC, date as dt_date, datetime, time

import pytest
from dobles import allow
from freezegun import freeze_time

from lykke.application.commands.day import AddAlarmToDayCommand, AddAlarmToDayHandler
from lykke.core.exceptions import BadRequestError
from lykke.domain.entities import DayEntity, DayTemplateEntity
from lykke.domain.value_objects import UserSettings
from tests.support.dobles import (
    create_day_repo_double,
    create_read_only_repos_double,
    create_uow_double,
    create_uow_factory_double,
)


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self) -> object:
        return self._ro_repos


TODAY = dt_date(2026, 3, 10)


@pytest.fixture
def handler() -> AddAlarmToDayHandler:
    day = DayEntity.create_for_date(TODAY, DayTemplateEntity(slug="default"))
    day_repo = create_day_repo_double()
    allow(day_repo).get.with_args(day.id).and_return(day)
    ro_repos = create_read_only_repos_double(day_repo=day_repo)
    return AddAlarmToDayHandler(
        user_settings=UserSettings(name="Test"),
        uow_factory=create_uow_factory_double(create_uow_double(day_repo=day_repo)),
        repository_factory=_RepositoryFactory(ro_repos),
    )


@pytest.mark.asyncio
@freeze_time("2026-03-10 09:00:30")
@pytest.mark.parametrize(
    ("at", "expected"),
    [
        (time(9), datetime(2026, 3, 10, 9, tzinfo=UTC)),
        # Tonight, before the next day starts.
        (time(1, 15), datetime(2026, 3, 11, 1, 15, tzinfo=UTC)),
    ],
)
async def test_adds_an_alarm_that_is_still_to_come(
    handler: AddAlarmToDayHandler, at: time, expected: datetime
) -> None:
    alarm = await handler.handle(AddAlarmToDayCommand(date=TODAY, name=None, time=at))
    assert alarm.datetime == expected


@pytest.mark.asyncio
@freeze_time("2026-03-10 09:00:30")
async def test_refuses_an_alarm_that_would_go_off_right_away(
    handler: AddAlarmToDayHandler,
) -> None:
    with pytest.raises(BadRequestError, match="8:59 am has already passed"):
        await handler.handle(
            AddAlarmToDayCommand(date=TODAY, name="Tea", time=time(8, 59))
        )

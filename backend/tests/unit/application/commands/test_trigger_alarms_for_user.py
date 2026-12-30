"""Alarms that go off, also when the machine was asleep at the time."""

from datetime import UTC, date as dt_date, datetime, time

import pytest

from lykke.application.commands.day import (
    TriggerAlarmsForUserCommand,
    TriggerAlarmsForUserHandler,
)
from lykke.core.exceptions import NotFoundError
from lykke.domain import value_objects
from lykke.domain.entities import DayEntity, DayTemplateEntity, UserEntity
from tests.support.dobles import (
    create_day_repo_double,
    create_read_only_repos_double,
    create_uow_double,
    create_uow_factory_double,
)

TODAY = dt_date(2025, 11, 27)
USER = UserEntity(name="Test")


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self, _user: object) -> object:
        return self._ro_repos


def _alarm(name: str, hour: int, minute: int = 0) -> value_objects.Alarm:
    return value_objects.Alarm(
        name=name,
        time=time(hour, minute),
        datetime=datetime(2025, 11, 27, hour, minute, tzinfo=UTC),
    )


async def _statuses_at(
    now: time, *alarms: value_objects.Alarm
) -> dict[str, value_objects.AlarmStatus]:
    day = DayEntity.create_for_date(
        TODAY, USER.id, DayTemplateEntity(user_id=USER.id, slug="default")
    )
    day.alarms = list(alarms)

    async def get(day_id: object) -> DayEntity:
        if day_id != day.id:
            raise NotFoundError("Day not found")
        return day

    day_repo = create_day_repo_double()
    day_repo.get = get
    handler = TriggerAlarmsForUserHandler(
        user=USER,
        uow_factory=create_uow_factory_double(create_uow_double()),
        repository_factory=_RepositoryFactory(
            create_read_only_repos_double(day_repo=day_repo)
        ),
    )
    await handler.handle(
        TriggerAlarmsForUserCommand(
            evaluation_datetime=datetime.combine(TODAY, now, tzinfo=UTC),
            target_date=TODAY,
        )
    )
    return {alarm.name: alarm.status for alarm in day.alarms}


@pytest.mark.asyncio
async def test_alarms_go_off_when_their_time_comes() -> None:
    statuses = await _statuses_at(
        time(8, 1), _alarm("first", 8), _alarm("second", 8, 1), _alarm("later", 9)
    )

    assert statuses == {
        "first": value_objects.AlarmStatus.TRIGGERED,
        "second": value_objects.AlarmStatus.TRIGGERED,
        "later": value_objects.AlarmStatus.ACTIVE,
    }


@pytest.mark.asyncio
async def test_only_the_last_missed_alarm_still_goes_off() -> None:
    statuses = await _statuses_at(
        time(12), _alarm("six", 6), _alarm("seven", 7), _alarm("eight", 8)
    )

    assert statuses == {
        "six": value_objects.AlarmStatus.CANCELLED,
        "seven": value_objects.AlarmStatus.CANCELLED,
        "eight": value_objects.AlarmStatus.TRIGGERED,
    }

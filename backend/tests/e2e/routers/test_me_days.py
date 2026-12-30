"""E2E tests for what the app does with today and tomorrow under /me."""

from datetime import date, datetime, time, timedelta

import pytest

from lykke.core.utils.dates import DayClock
from lykke.domain.entities import (
    DayEntity,
    RoutineDefinitionEntity,
    TaskDefinitionEntity,
)
from lykke.domain.value_objects import (
    Alarm,
    AlarmStatus,
    BrainDumpQuery,
    BrainDumpStatus,
    DayOfWeek,
    RecurrenceSchedule,
    RoutineDefinitionTask,
    TaskCategory,
    TaskFrequency,
    TaskQuery,
    TaskType,
)
from lykke.infrastructure.repositories import (
    BrainDumpRepository,
    DayRepository,
    RoutineDefinitionRepository,
    TaskDefinitionRepository,
    TaskRepository,
)
from tests.e2e.conftest import schedule_day

_CLOCK = DayClock()
_LAST_MINUTE = "02:59:00"  # Of a day, so it's never in the past.


def _date(day: str) -> date:
    return _CLOCK.today() if day == "today" else _CLOCK.tomorrow()


async def _add_routine(name: str, schedule: RecurrenceSchedule) -> str:
    task = await TaskDefinitionRepository().put(
        TaskDefinitionEntity(name=f"{name} task", description="", type=TaskType.CHORE)
    )
    routine = await RoutineDefinitionRepository().put(
        RoutineDefinitionEntity(
            name=name,
            category=TaskCategory.HOUSE,
            routine_definition_schedule=schedule,
            tasks=[RoutineDefinitionTask(task_definition_id=task.id, name=task.name)],
        )
    )
    return str(routine.id)


async def _alarms(day: str) -> list[Alarm]:
    return (await DayRepository().get(DayEntity.id_from_date(_date(day)))).alarms


@pytest.mark.asyncio
async def test_tomorrow_shows_what_is_planned(authenticated_client) -> None:
    client = await authenticated_client()
    await _add_routine("Morning", RecurrenceSchedule(frequency=TaskFrequency.DAILY))
    for name, day in (("Dentist", "tomorrow"), ("Standup", "today")):
        created = client.post(
            "/calendar-entries/",
            json={
                "name": name,
                "starts_at": _CLOCK.at(_date(day), time(10)).isoformat(),
                "ends_at": _CLOCK.at(_date(day), time(11)).isoformat(),
            },
        )
        assert created.status_code == 201, created.json()
    assert client.get("/me/tomorrow/day").status_code == 404

    # The second time, it's already there.
    for _ in range(2):
        planned = client.post("/me/tomorrow/ensure-scheduled")
        assert planned.status_code == 200
        assert planned.json()["date"] == _CLOCK.tomorrow().isoformat()

    assert client.get("/me/tomorrow/day").json() == planned.json()
    [entry] = client.get("/me/tomorrow/calendar-entries").json()
    assert (entry["name"], entry["date"]) == ("Dentist", _CLOCK.tomorrow().isoformat())
    [task] = client.get("/me/tomorrow/tasks").json()
    assert task["name"] == "Morning task"
    [routine] = client.get("/me/tomorrow/routines").json()
    assert routine["name"] == "Morning"


@pytest.mark.asyncio
async def test_rescheduling_tomorrow_follows_the_routines(authenticated_client) -> None:
    client = await authenticated_client()
    client.post("/me/tomorrow/ensure-scheduled")
    await _add_routine("Morning", RecurrenceSchedule(frequency=TaskFrequency.DAILY))

    for _ in range(2):
        response = client.put("/me/tomorrow/reschedule")
        assert response.status_code == 200
        assert response.json()["date"] == _CLOCK.tomorrow().isoformat()

    assert [
        routine["name"] for routine in client.get("/me/tomorrow/routines").json()
    ] == ["Morning"]


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("day", "other"), [("today", "tomorrow"), ("tomorrow", "today")]
)
async def test_an_alarm_is_added_snoozed_and_removed(
    authenticated_client, day: str, other: str
) -> None:
    client = await authenticated_client()
    await schedule_day(_CLOCK.today())
    await schedule_day(_CLOCK.tomorrow())
    alarm = {"name": "Go to bed", "time": _LAST_MINUTE}

    added = client.post(f"/me/{day}/alarms", params=alarm)
    assert added.status_code == 200
    [saved] = await _alarms(day)
    assert (saved.name, saved.status) == ("Go to bed", AlarmStatus.ACTIVE)
    assert str(saved.id) == added.json()["id"]
    assert await _alarms(other) == []

    until = _CLOCK.at(_date(day), time(2, 59)) + timedelta(minutes=10)
    snoozed = client.patch(
        f"/me/{day}/alarms/{saved.id}",
        params={"status": "SNOOZED", "snoozed_until": until.isoformat()},
    )
    assert snoozed.status_code == 200
    assert datetime.fromisoformat(snoozed.json()["snoozed_until"]) == until
    [saved] = await _alarms(day)
    assert (saved.status, saved.snoozed_until) == (AlarmStatus.SNOOZED, until)

    removed = client.delete(f"/me/{day}/alarms", params=alarm)
    assert removed.status_code == 200
    assert removed.json()["name"] == "Go to bed"
    assert await _alarms(day) == []


@pytest.mark.asyncio
async def test_a_brain_dump_is_added_punted_and_removed(authenticated_client) -> None:
    client = await authenticated_client()
    await schedule_day(_CLOCK.today())
    today = BrainDumpQuery(date=_CLOCK.today())

    added = client.post("/me/today/brain-dump", params={"text": "Gift for Kim"})
    assert added.status_code == 200
    [item] = await BrainDumpRepository().search(today)
    assert (item.text, item.status) == ("Gift for Kim", BrainDumpStatus.ACTIVE)
    path = f"/me/today/brain-dump/{item.id}"

    assert client.patch(path, params={"status": "PUNT"}).json()["status"] == "PUNT"
    [item] = await BrainDumpRepository().search(today)
    assert item.status == BrainDumpStatus.PUNT

    assert client.delete(path).status_code == 200
    assert await BrainDumpRepository().search(today) == []


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("day", "other"), [("today", "tomorrow"), ("tomorrow", "today")]
)
async def test_a_routine_for_another_day_can_be_added(
    authenticated_client, day: str, other: str
) -> None:
    client = await authenticated_client()
    weekday = DayOfWeek((_CLOCK.today() + timedelta(days=3)).weekday())
    routine_id = await _add_routine(
        "Cleaning",
        RecurrenceSchedule(frequency=TaskFrequency.CUSTOM_WEEKLY, weekdays=[weekday]),
    )
    await schedule_day(_CLOCK.today())
    await schedule_day(_CLOCK.tomorrow())

    # Adding it again doesn't add its tasks again.
    for _ in range(2):
        added = client.post(
            f"/me/{day}/routines", params={"routine_definition_id": routine_id}
        )
        assert added.status_code == 200
        assert [task["name"] for task in added.json()] == ["Cleaning task"]

    tasks = await TaskRepository().search(TaskQuery(date=_date(day)))
    assert [task.name for task in tasks] == ["Cleaning task"]
    assert await TaskRepository().search(TaskQuery(date=_date(other))) == []

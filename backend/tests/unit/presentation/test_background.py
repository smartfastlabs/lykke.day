"""Running commands in the background, at the right time."""

import asyncio
from collections import Counter
from datetime import datetime
from zoneinfo import ZoneInfo

import pytest

from lykke.application.background import collect_commands, run_after_commit
from lykke.application.commands.calendar import SyncAllCalendarsCommand
from lykke.application.commands.day import (
    StartNewDayCommand,
    TriggerAlarmsCommand,
)
from lykke.core.exceptions import ConflictError
from lykke.core.utils.dates import DayClock
from lykke.infrastructure.gateways import InMemoryPubSubGateway
from lykke.presentation.background import BackgroundRunner
from lykke.presentation.background.scheduler import find_due_commands

CHICAGO = ZoneInfo("America/Chicago")
EVERY_MINUTE = {
    "SyncAllCalendarsCommand": 1,
    "TriggerAlarmsCommand": 1,
    "EvaluateTimingStatusCommand": 1,
    "CalendarEntryNotificationCommand": 1,
    "MorningOverviewCommand": 1,
}


def _due(since: str, now: str) -> Counter[str]:
    commands = find_due_commands(
        datetime.fromisoformat(since).replace(tzinfo=CHICAGO),
        datetime.fromisoformat(now).replace(tzinfo=CHICAGO),
        DayClock(CHICAGO.key),
    )
    return Counter(type(command).__name__ for command in commands)


@pytest.mark.parametrize(
    ("since", "now", "extra"),
    [
        ("2025-11-27T10:04:00.1", "2025-11-27T10:05:00.1", {}),
        (
            "2025-11-27T10:19:00.1",
            "2025-11-27T10:20:00.1",
            {"SmartNotificationCommand": 1},
        ),
        (
            "2025-11-27T02:59:00.1",
            "2025-11-27T03:00:00.1",
            {"SmartNotificationCommand": 1, "StartNewDayCommand": 1},
        ),
        (
            "2025-11-27T07:59:00.1",
            "2025-11-27T08:00:00.1",
            {"SmartNotificationCommand": 1, "UserStatusUseCaseCommand": 1},
        ),
        # Asleep for a weekend: everything once.
        (
            "2025-11-28T18:30:00",
            "2025-12-01T09:12:00",
            {
                "SmartNotificationCommand": 1,
                "UserStatusUseCaseCommand": 1,
                "StartNewDayCommand": 1,
            },
        ),
    ],
)
def test_finds_what_is_due_in_the_owners_time(since, now, extra) -> None:
    assert _due(since, now) == {**EVERY_MINUTE, **extra}


def test_nothing_is_due_twice_in_the_same_minute() -> None:
    assert _due("2025-11-27T10:20:00.1", "2025-11-27T10:20:30") == {}


def test_a_skipped_hour_still_starts_the_day() -> None:
    # Clocks went from 02:00 to 03:00 that night.
    due = _due("2025-03-09T01:59:00", "2025-03-09T03:00:00")
    assert due["StartNewDayCommand"] == 1


class _Handlers:
    """The owner's handlers, which note when they start and end."""

    def __init__(self, error: Exception | None = None) -> None:
        self.log: list[str] = []
        self._error = error

    def create(self, _handler_class: type) -> _Handlers:
        return self

    async def handle(self, command: object) -> None:
        name = type(command).__name__
        self.log.append(f"start {name}")
        await asyncio.sleep(0.01)
        self.log.append(f"end {name}")
        if self._error is not None:
            raise self._error


def _runner(monkeypatch, handlers: _Handlers | None) -> BackgroundRunner:
    runner = BackgroundRunner(InMemoryPubSubGateway())

    def get_handlers() -> _Handlers | None:
        return handlers

    monkeypatch.setattr(runner, "get_handlers", get_handlers)
    return runner


async def _finish(runner: BackgroundRunner) -> None:
    await asyncio.wait_for(asyncio.gather(*runner._tasks), 1)


@pytest.mark.asyncio
async def test_commands_of_one_type_take_turns(monkeypatch) -> None:
    handlers = _Handlers()
    runner = _runner(monkeypatch, handlers)
    for command in (
        SyncAllCalendarsCommand(),
        SyncAllCalendarsCommand(),
        TriggerAlarmsCommand(),
    ):
        runner.start(command)
    await asyncio.sleep(0)
    assert runner.is_running(SyncAllCalendarsCommand)
    assert not runner.is_running(StartNewDayCommand)
    await _finish(runner)

    assert handlers.log.index("start TriggerAlarmsCommand") == 1
    syncs = [entry for entry in handlers.log if "Sync" in entry]
    assert syncs == ["start SyncAllCalendarsCommand", "end SyncAllCalendarsCommand"] * 2


@pytest.mark.asyncio
@pytest.mark.parametrize("error", [ConflictError("Busy"), RuntimeError("Broken")])
async def test_a_failure_does_not_stop_what_comes_next(monkeypatch, error) -> None:
    handlers = _Handlers(error)
    runner = _runner(monkeypatch, handlers)
    runner.start(StartNewDayCommand())
    runner.start(StartNewDayCommand())
    await _finish(runner)

    assert len(handlers.log) == 4


@pytest.mark.asyncio
async def test_does_nothing_before_setup_and_stops_on_shutdown(monkeypatch) -> None:
    before_setup = _runner(monkeypatch, None)
    before_setup.start(StartNewDayCommand())
    await _finish(before_setup)

    handlers = _Handlers()
    runner = _runner(monkeypatch, handlers)
    runner.start(StartNewDayCommand())
    await asyncio.sleep(0)
    await runner.stop()
    assert "end StartNewDayCommand" not in handlers.log


@pytest.mark.asyncio
async def test_a_command_does_not_join_the_unit_of_work_it_came_from(
    monkeypatch,
) -> None:
    joined = []

    class _Nosy(_Handlers):
        async def handle(self, command: object) -> None:
            try:
                run_after_commit(command)
                joined.append(command)
            except RuntimeError:
                pass

    runner = _runner(monkeypatch, _Nosy())
    with collect_commands():
        runner.start(StartNewDayCommand())
        await _finish(runner)

    assert joined == []

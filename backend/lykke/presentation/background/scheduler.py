"""Deciding when background commands run."""

import asyncio
from collections.abc import Callable, Iterator
from dataclasses import dataclass
from datetime import UTC, datetime, time, timedelta

from loguru import logger

from lykke.application.commands.base import Command
from lykke.application.commands.brain_dump import ProcessBrainDumpCommand
from lykke.application.commands.calendar import SyncAllCalendarsCommand
from lykke.application.commands.day import StartNewDayCommand, TriggerAlarmsCommand
from lykke.application.commands.message import ProcessChatMessageCommand
from lykke.application.commands.notifications import (
    CalendarEntryNotificationCommand,
    MorningOverviewCommand,
    SmartNotificationCommand,
)
from lykke.application.commands.timing_status import EvaluateTimingStatusCommand
from lykke.application.commands.user_check_in import UserStatusUseCaseCommand
from lykke.application.queries import (
    GetUnfinishedWorkHandler,
    GetUnfinishedWorkQuery,
)
from lykke.core.utils.dates import DayClock, resolve_timezone

from .runner import BackgroundRunner

_MINUTE = timedelta(minutes=1)
# Everything runs at least daily, so there's no need to look back further than this.
_LONGEST_GAP = timedelta(days=1)


@dataclass(frozen=True)
class _Job:
    """A command, and when to run it in local time."""

    # Gets when the scheduler last looked.
    build: Callable[[datetime], Command]
    is_time: Callable[[time], bool]


def _every_minute(_now: time) -> bool:
    return True


_JOBS = (
    # Each calendar knows when its turn is.
    _Job(lambda _: SyncAllCalendarsCommand(), _every_minute),
    _Job(lambda _: TriggerAlarmsCommand(), _every_minute),
    _Job(lambda since: EvaluateTimingStatusCommand(since=since), _every_minute),
    _Job(lambda _: CalendarEntryNotificationCommand(), _every_minute),
    _Job(lambda since: MorningOverviewCommand(since=since), _every_minute),
    _Job(
        lambda _: SmartNotificationCommand(triggered_by="scheduled"),
        lambda now: now.minute in {0, 20, 30, 50},
    ),
    _Job(
        lambda _: UserStatusUseCaseCommand(),
        lambda now: now in {time(8), time(12), time(18)},
    ),
)


def _minutes_between(since: datetime, now: datetime) -> Iterator[datetime]:
    minute = max(since, now - _LONGEST_GAP).replace(second=0, microsecond=0) + _MINUTE
    while minute <= now:
        yield minute
        minute += _MINUTE


def find_due_commands(
    since: datetime, now: datetime, day_clock: DayClock
) -> list[Command]:
    """Find what should have started since the last look.

    Several minutes can have passed if the machine was asleep. Each command then runs
    once, however often it was missed.
    """
    timezone = resolve_timezone(day_clock.timezone)
    times = {
        minute.astimezone(timezone).time() for minute in _minutes_between(since, now)
    }
    commands = [job.build(since) for job in _JOBS if any(map(job.is_time, times))]
    # Not a job with a time, because that time can be skipped when the clocks change.
    if day_clock.date_of(since) != day_clock.date_of(now):
        commands.append(StartNewDayCommand())
    return commands


class Scheduler:
    """Starts background commands when it's time."""

    def __init__(self, runner: BackgroundRunner) -> None:
        self._runner = runner

    async def run(self) -> None:
        """Keep going until cancelled."""
        since: datetime | None = None
        while True:
            now = datetime.now(UTC)
            try:
                if await self._look(since, now):
                    since = now
            except Exception:  # pylint: disable=broad-except
                logger.exception("Couldn't start background work")
            await asyncio.sleep(60 - now.second - now.microsecond / 1_000_000)

    async def _look(self, since: datetime | None, now: datetime) -> bool:
        """Start what is due, and return whether Lykke is set up."""
        handlers = self._runner.get_handlers()
        if handlers is None:
            return False
        day_clock = handlers.user_settings.day_clock

        if since is not None:
            for command in find_due_commands(since, now, day_clock):
                if not self._runner.is_running(type(command)):
                    self._runner.start(command)
            return True

        # Just started, so pick up what was missed or cut short.
        self._runner.start(StartNewDayCommand())
        unfinished = await handlers.query_factory.create(
            GetUnfinishedWorkHandler
        ).handle(GetUnfinishedWorkQuery())
        for message in unfinished.messages:
            self._runner.start(ProcessChatMessageCommand(message_id=message.id))
        for item in unfinished.brain_dumps:
            self._runner.start(ProcessBrainDumpCommand(date=item.date, item_id=item.id))
        return True

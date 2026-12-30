"""Command to begin today."""

from dataclasses import dataclass
from datetime import timedelta

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    DayRepositoryReadOnlyProtocol,
    TaskRepositoryReadOnlyProtocol,
)
from lykke.application.unit_of_work import UnitOfWorkProtocol
from lykke.core.exceptions import NotFoundError
from lykke.domain import value_objects
from lykke.domain.entities import DayEntity

from .schedule_day import ScheduleDayCommand, ScheduleDayHandler


@dataclass(frozen=True)
class StartNewDayCommand(Command):
    """Command to schedule today and move open apps over to it."""


class StartNewDayHandler(BaseCommandHandler[StartNewDayCommand, None]):
    """Schedules today, unless that was done ahead of time, and tells open apps."""

    schedule_day_handler: ScheduleDayHandler
    day_ro_repo: DayRepositoryReadOnlyProtocol
    task_ro_repo: TaskRepositoryReadOnlyProtocol

    async def handle(self, command: StartNewDayCommand) -> None:
        """Begin today. Doing it again changes nothing."""
        today = self.user_settings.day_clock.today()
        context = await self.schedule_day_handler.handle(ScheduleDayCommand(date=today))
        async with self.new_uow() as uow:
            await self._take_over_what_was_snoozed(uow, context.day)
            context.day.announce()
            uow.add(context.day)

    async def _take_over_what_was_snoozed(
        self, uow: UnitOfWorkProtocol, today: DayEntity
    ) -> None:
        """Bring along what was snoozed until some time today."""
        starts_at, _ = self.user_settings.day_clock.bounds(today.date)
        yesterday = today.date - timedelta(days=1)
        try:
            previous = await self.day_ro_repo.get(DayEntity.id_from_date(yesterday))
        except NotFoundError:
            return

        today.take_over_snoozed_alarms(previous, starts_at)
        if previous.has_events():
            uow.add(previous)

        # Routines have their own tasks for today.
        tasks = await self.task_ro_repo.search(
            value_objects.TaskQuery(date=yesterday, is_adhoc=True)
        )
        for task in tasks:
            if task.snoozed_until is not None and task.snoozed_until >= starts_at:
                uow.add(task.reschedule(today.date))

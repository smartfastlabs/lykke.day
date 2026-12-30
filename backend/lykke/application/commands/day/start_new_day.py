"""Command to begin today."""

from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.core.utils.dates import get_current_date

from .schedule_day import ScheduleDayCommand, ScheduleDayHandler


@dataclass(frozen=True)
class StartNewDayCommand(Command):
    """Command to schedule today and move open apps over to it."""


class StartNewDayHandler(BaseCommandHandler[StartNewDayCommand, None]):
    """Schedules today, unless that was done ahead of time, and tells open apps."""

    schedule_day_handler: ScheduleDayHandler

    async def handle(self, command: StartNewDayCommand) -> None:
        """Begin today. Doing it again changes nothing."""
        today = get_current_date(self.user.settings.timezone)
        context = await self.schedule_day_handler.handle(ScheduleDayCommand(date=today))
        async with self.new_uow() as uow:
            context.day.announce()
            uow.add(context.day)

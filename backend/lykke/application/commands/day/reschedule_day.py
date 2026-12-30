"""Command to reschedule a day - clean up and recreate tasks and routines."""

from dataclasses import dataclass
from datetime import date as dt_date
from uuid import UUID

from loguru import logger

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.commands.day.schedule_day import (
    ScheduleDayCommand,
    ScheduleDayHandler,
)
from lykke.application.repositories import DayRepositoryReadOnlyProtocol
from lykke.domain import value_objects
from lykke.domain.entities import DayEntity


@dataclass(frozen=True)
class RescheduleDayCommand(Command):
    """Command to reschedule a day."""

    date: dt_date
    template_id: UUID | None = None


class RescheduleDayHandler(
    BaseCommandHandler[RescheduleDayCommand, value_objects.DayContext]
):
    """Plans a day again, instead of what was planned for it before."""

    schedule_day_handler: ScheduleDayHandler
    day_ro_repo: DayRepositoryReadOnlyProtocol

    async def handle(self, command: RescheduleDayCommand) -> value_objects.DayContext:
        """Replace a day's planned tasks and routines with fresh ones.

        Tasks that were added by hand stay.

        Args:
            command: The command containing the date and optional template ID

        Returns:
            A DayContext with the rescheduled day and tasks
        """
        logger.info(f"Rescheduling day for {command.date}")

        async with self.new_uow() as uow:
            day = await self.day_ro_repo.get(DayEntity.id_from_date(command.date))
            day_context = await self.schedule_day_handler.schedule_day_in_uow(
                uow,
                ScheduleDayCommand(date=command.date, template_id=command.template_id),
                existing_day=day,
                force=True,
            )

            logger.info(f"Successfully rescheduled day for {command.date}")

            return day_context

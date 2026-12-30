"""Command to delete a calendar."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import (
    CalendarEntryRepositoryReadOnlyProtocol,
    CalendarEntrySeriesRepositoryReadOnlyProtocol,
    CalendarRepositoryReadOnlyProtocol,
)
from lykke.application.unit_of_work import UnitOfWorkProtocol
from lykke.domain import value_objects
from lykke.domain.entities import CalendarEntity


@dataclass(frozen=True)
class DeleteCalendarCommand(Command):
    """Command to delete a calendar."""

    calendar_id: UUID


class DeleteCalendarHandler(BaseCommandHandler[DeleteCalendarCommand, None]):
    """Deletes a calendar."""

    calendar_ro_repo: CalendarRepositoryReadOnlyProtocol
    calendar_entry_ro_repo: CalendarEntryRepositoryReadOnlyProtocol
    calendar_entry_series_ro_repo: CalendarEntrySeriesRepositoryReadOnlyProtocol

    async def handle(self, command: DeleteCalendarCommand) -> None:
        """Delete a calendar.

        Args:
            command: The command containing the calendar ID to delete

        Raises:
            NotFoundError: If calendar not found
        """
        async with self.new_uow() as uow:
            calendar = await self.calendar_ro_repo.get(command.calendar_id)
            await self.delete(calendar, uow)

    async def delete(self, calendar: CalendarEntity, uow: UnitOfWorkProtocol) -> None:
        """Delete a calendar with everything in it."""
        for entry in await self.calendar_entry_ro_repo.search(
            value_objects.CalendarEntryQuery(calendar_id=calendar.id)
        ):
            # Removing a calendar isn't news about each of its events.
            uow.add(entry.delete_silently())
        for series in await self.calendar_entry_series_ro_repo.search(
            value_objects.CalendarEntrySeriesQuery(calendar_id=calendar.id)
        ):
            await uow.delete(series)
        await uow.delete(calendar)

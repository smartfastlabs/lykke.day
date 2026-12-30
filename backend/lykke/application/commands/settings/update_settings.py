"""Command to change some of the settings."""

from dataclasses import dataclass
from datetime import timedelta

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import SettingsStoreProtocol
from lykke.application.repositories import (
    CalendarEntryRepositoryReadOnlyProtocol,
    DayRepositoryReadOnlyProtocol,
)
from lykke.core.utils.dates import DayClock, get_current_datetime
from lykke.domain.value_objects import (
    CalendarEntryQuery,
    DayQuery,
    Settings,
    SettingsUpdate,
)
from lykke.domain.value_objects.update import CalendarEntryUpdateObject


@dataclass(frozen=True)
class UpdateSettingsCommand(Command):
    """Command to change some of the settings."""

    update: SettingsUpdate


class UpdateSettingsHandler(BaseCommandHandler[UpdateSettingsCommand, Settings]):
    """Changes the settings that are in the update, and leaves the rest alone."""

    settings_store: SettingsStoreProtocol
    calendar_entry_ro_repo: CalendarEntryRepositoryReadOnlyProtocol
    day_ro_repo: DayRepositoryReadOnlyProtocol

    async def handle(self, command: UpdateSettingsCommand) -> Settings:
        """Update the settings, and return all of them."""
        # Read again, because self.settings may be out of date by now.
        current = self.settings_store.get()
        updated = command.update.merge(current)
        self.settings_store.save(updated)
        if updated.day_clock != current.day_clock:
            await self._move_days(current.day_clock, updated.day_clock)
            await self._move_calendar_entries(current.day_clock, updated.day_clock)
        return updated

    async def _move_days(self, before: DayClock, after: DayClock) -> None:
        """Let alarms ring at the time they show. Only today and tomorrow have any."""
        dates = {
            before.today(),
            before.tomorrow(),
            after.today(),
            after.tomorrow(),
        }
        async with self.new_uow() as uow:
            for date in dates:
                for day in await self.day_ro_repo.search(DayQuery(date=date)):
                    uow.add(day.move_to_clock(before, after))

    async def _move_calendar_entries(self, before: DayClock, after: DayClock) -> None:
        """Move what's still to come to the day it's on now.

        The days that are over stay as they were.
        """
        async with self.new_uow() as uow:
            entries = await self.calendar_entry_ro_repo.search(
                CalendarEntryQuery(
                    starts_at_after=get_current_datetime() - timedelta(days=1)
                )
            )
            for entry in entries:
                if entry.date_by(before) != entry.date_by(after):
                    # Saving is enough, because that works out the day.
                    uow.add(
                        entry.apply_calendar_entry_update_silently(
                            CalendarEntryUpdateObject()
                        )
                    )

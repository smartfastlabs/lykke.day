"""Command to ensure the first-party Lykke calendar exists."""

from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import CalendarRepositoryReadOnlyProtocol
from lykke.domain import value_objects
from lykke.domain.entities import CalendarEntity

_PLATFORM_ID = "lykke"


@dataclass(frozen=True)
class EnsureLykkeCalendarCommand(Command):
    """Command to ensure there is a Lykke (first-party) calendar. Creates it if missing."""


class EnsureLykkeCalendarHandler(
    BaseCommandHandler[EnsureLykkeCalendarCommand, CalendarEntity]
):
    """Ensures the Lykke calendar exists, creating it lazily if not."""

    calendar_ro_repo: CalendarRepositoryReadOnlyProtocol

    async def handle(self, command: EnsureLykkeCalendarCommand) -> CalendarEntity:
        """Ensure Lykke calendar exists; create if missing."""
        existing = await self.calendar_ro_repo.search_one_or_none(
            value_objects.CalendarQuery(platform_id=_PLATFORM_ID)
        )
        if existing is not None:
            return existing

        async with self.new_uow() as uow:
            calendar = CalendarEntity(
                name="Lykke Calendar",
                platform="lykke",
                platform_id=_PLATFORM_ID,
                auth_token_id=None,
            )
            calendar.create()
            return uow.add(calendar)

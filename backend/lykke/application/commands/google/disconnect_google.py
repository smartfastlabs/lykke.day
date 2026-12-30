"""Command to forget a Google sign-in."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.commands.calendar.delete_calendar import (
    DeleteCalendarCommand,
    DeleteCalendarHandler,
)
from lykke.application.gateways.google_protocol import GoogleCalendarGatewayProtocol
from lykke.application.repositories import (
    AuthTokenRepositoryReadOnlyProtocol,
    CalendarRepositoryReadOnlyProtocol,
)


@dataclass(frozen=True)
class DisconnectGoogleCommand(Command):
    """Command to disconnect a Google account."""

    auth_token_id: UUID
    # Also remove the account's calendars and events from Lykke.
    delete_calendars: bool = False


class DisconnectGoogleHandler(BaseCommandHandler[DisconnectGoogleCommand, bool]):
    """Forgets the sign-in here, and asks Google to do the same."""

    google_gateway: GoogleCalendarGatewayProtocol
    delete_calendar_handler: DeleteCalendarHandler
    auth_token_ro_repo: AuthTokenRepositoryReadOnlyProtocol
    calendar_ro_repo: CalendarRepositoryReadOnlyProtocol

    async def handle(self, command: DisconnectGoogleCommand) -> bool:
        """Disconnect, and return whether Google confirmed it too."""
        token = await self.auth_token_ro_repo.get(command.auth_token_id)
        async with self.new_uow() as uow:
            for calendar in await self.calendar_ro_repo.all():
                if calendar.auth_token_id != token.id:
                    continue
                if command.delete_calendars:
                    await self.delete_calendar_handler.delete(calendar, uow)
                else:
                    uow.add(calendar.disconnect())
            await uow.delete(token)

        # Last, so that being offline doesn't keep the sign-in around here.
        return await self.google_gateway.revoke(token)

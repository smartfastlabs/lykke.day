"""Command to save a Google sign-in and import its calendars."""

from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.google_protocol import GoogleCalendarGatewayProtocol
from lykke.application.repositories import (
    AuthTokenRepositoryReadOnlyProtocol,
    CalendarRepositoryReadOnlyProtocol,
)
from lykke.domain.entities import AuthTokenEntity, CalendarEntity
from lykke.domain.events.base import EntityUpdatedEvent
from lykke.domain.value_objects.update import AuthTokenUpdateObject


@dataclass(frozen=True)
class ConnectGoogleCommand(Command):
    """Command to connect a Google account, or reconnect one."""

    token: AuthTokenEntity


@dataclass(frozen=True)
class ConnectGoogleResult:
    """What connecting did."""

    account: str
    reconnected: bool
    calendars: list[CalendarEntity]


class ConnectGoogleHandler(
    BaseCommandHandler[ConnectGoogleCommand, ConnectGoogleResult]
):
    """Saves the sign-in, and adds calendars Lykke doesn't know yet."""

    google_gateway: GoogleCalendarGatewayProtocol
    auth_token_ro_repo: AuthTokenRepositoryReadOnlyProtocol
    calendar_ro_repo: CalendarRepositoryReadOnlyProtocol

    async def handle(self, command: ConnectGoogleCommand) -> ConnectGoogleResult:
        """Connect the account. Doing it again updates it instead of adding a copy."""
        token = command.token
        found = await self.google_gateway.list_calendars(token)
        # Every account has one primary calendar, named after its address. Other calendars
        # can be shared between accounts, so they don't say which account this is.
        primary = next(calendar for calendar in found if calendar.is_primary)

        async with self.new_uow() as uow:
            known = {
                calendar.platform_id: calendar
                for calendar in await self.calendar_ro_repo.all()
                if calendar.platform == "google"
            }
            known_primary = known.get(primary.platform_id)
            token_id = known_primary.auth_token_id if known_primary else None
            if token_id is not None:
                existing = await self.auth_token_ro_repo.get(token_id)
                token = token.clone(id=existing.id, created_at=existing.created_at)
                token.add_event(
                    EntityUpdatedEvent(
                        user_id=self.user.id, update_object=AuthTokenUpdateObject()
                    )
                )
                uow.add(token)
            else:
                await uow.create(token)

            calendars = []
            for item in found:
                calendar = known.get(item.platform_id)
                if calendar is None:
                    calendar = CalendarEntity(
                        user_id=self.user.id,
                        name=item.name,
                        platform="google",
                        platform_id=item.platform_id,
                        auth_token_id=token.id,
                        # A good start; the others are switched on in the app.
                        sync_enabled=item.is_primary,
                    )
                    await uow.create(calendar)
                elif calendar.auth_token_id == token.id or not calendar.is_syncing_fine:
                    calendar = uow.add(calendar.connect(token.id))
                # Otherwise it's a shared calendar that works through another account.
                calendars.append(calendar)

        return ConnectGoogleResult(
            account=primary.platform_id,
            reconnected=token_id is not None,
            calendars=calendars,
        )

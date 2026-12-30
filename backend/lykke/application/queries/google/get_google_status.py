"""Query to get which Google accounts are connected."""

from dataclasses import dataclass
from uuid import UUID

from lykke.application.gateways.google_sign_in_protocol import (
    GoogleSignInGatewayProtocol,
)
from lykke.application.queries.base import BaseQueryHandler, Query
from lykke.application.repositories import (
    AuthTokenRepositoryReadOnlyProtocol,
    CalendarRepositoryReadOnlyProtocol,
)
from lykke.domain import value_objects
from lykke.domain.entities import CalendarEntity


@dataclass(frozen=True)
class GetGoogleStatusQuery(Query):
    """Query to get which Google accounts are connected."""


@dataclass(frozen=True)
class GoogleAccount:
    """A connected Google account and the calendars that are read through it."""

    auth_token_id: UUID
    name: str
    calendars: list[CalendarEntity]


@dataclass(frozen=True)
class GoogleStatus:
    """How far connecting Google has come."""

    has_client: bool
    accounts: list[GoogleAccount]


class GetGoogleStatusHandler(BaseQueryHandler[GetGoogleStatusQuery, GoogleStatus]):
    """Gets the connected Google accounts."""

    google_sign_in_gateway: GoogleSignInGatewayProtocol
    auth_token_ro_repo: AuthTokenRepositoryReadOnlyProtocol
    calendar_ro_repo: CalendarRepositoryReadOnlyProtocol

    async def handle(self, query: GetGoogleStatusQuery) -> GoogleStatus:
        """Get the connected accounts."""
        tokens = await self.auth_token_ro_repo.search(
            value_objects.AuthTokenQuery(platform="google")
        )
        calendars = await self.calendar_ro_repo.all()
        accounts = []
        for token in tokens:
            own = [c for c in calendars if c.auth_token_id == token.id]
            # A primary calendar is named after its account; the rest are at google.com.
            names = [
                c.platform_id for c in own if not c.platform_id.endswith("google.com")
            ]
            accounts.append(
                GoogleAccount(
                    auth_token_id=token.id,
                    name=names[0] if names else "Google account",
                    calendars=own,
                )
            )
        return GoogleStatus(
            has_client=self.google_sign_in_gateway.has_client(), accounts=accounts
        )

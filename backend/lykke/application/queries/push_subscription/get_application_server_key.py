"""Query to get the key that a browser needs to subscribe to notifications."""

from dataclasses import dataclass

from lykke.application.gateways.web_push_protocol import WebPushGatewayProtocol
from lykke.application.queries.base import BaseQueryHandler, Query


@dataclass(frozen=True)
class GetApplicationServerKeyQuery(Query):
    """Query to get the key that a browser needs to subscribe to notifications."""


class GetApplicationServerKeyHandler(
    BaseQueryHandler[GetApplicationServerKeyQuery, str]
):
    """Gets the public half of what notifications are signed with."""

    web_push_gateway: WebPushGatewayProtocol

    async def handle(self, query: GetApplicationServerKeyQuery) -> str:
        """Get the public key."""
        _ = query
        return self.web_push_gateway.get_application_server_key()

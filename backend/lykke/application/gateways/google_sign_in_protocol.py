"""Protocol for signing in to Google from the machine Lykke runs on."""

from typing import Any, Protocol
from uuid import UUID

from lykke.domain.entities import AuthTokenEntity


class GoogleSignInGatewayProtocol(Protocol):
    """Protocol defining the interface for signing in with the owner's Google client."""

    def has_client(self) -> bool:
        """Whether a Google client was saved."""
        ...

    def save_client(self, config: dict[str, Any]) -> None:
        """Save a Google client, replacing any earlier one."""
        ...

    async def sign_in(
        self, user_id: UUID, *, open_browser: bool, port: int
    ) -> AuthTokenEntity:
        """Let the owner sign in with their browser, and return what Google grants.

        Raises:
            GoogleConnectionError: If that didn't work, or access was denied.
        """
        ...

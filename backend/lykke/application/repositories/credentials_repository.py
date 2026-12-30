"""Protocols for CredentialsRepository."""

from typing import Protocol

from lykke.domain.value_objects import Credentials


class CredentialsRepositoryReadOnlyProtocol(Protocol):
    """Read-only protocol for what the password is checked against."""

    async def get(self) -> Credentials | None:
        """Get the credentials, or None if Lykke isn't set up yet."""
        ...


class CredentialsRepositoryReadWriteProtocol(
    CredentialsRepositoryReadOnlyProtocol, Protocol
):
    """Read-write protocol for what the password is checked against."""

    async def save(self, credentials: Credentials) -> None:
        """Replace the credentials."""
        ...

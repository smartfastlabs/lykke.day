"""Protocols for SettingsRepository."""

from typing import Protocol

from lykke.domain.value_objects import Settings


class SettingsRepositoryReadOnlyProtocol(Protocol):
    """Read-only protocol for the settings, of which there is one set."""

    async def get(self) -> Settings:
        """Get the settings, or the defaults if nothing was ever changed."""
        ...


class SettingsRepositoryReadWriteProtocol(SettingsRepositoryReadOnlyProtocol, Protocol):
    """Read-write protocol for the settings."""

    async def save(self, settings: Settings) -> None:
        """Replace the settings."""
        ...

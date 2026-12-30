"""Protocols for where the settings and the password's hash are kept."""

from typing import Protocol

from lykke.domain.value_objects import Credentials, UserSettings


class UserSettingsStoreProtocol(Protocol):
    """Keeps the settings."""

    def get(self) -> UserSettings:
        """Get the settings, or the defaults if nothing was ever changed."""
        ...

    def save(self, user_settings: UserSettings) -> None:
        """Replace the settings."""
        ...


class CredentialsStoreProtocol(Protocol):
    """Keeps what the password is checked against."""

    def get(self) -> Credentials | None:
        """Get the credentials, or None if Lykke isn't set up yet."""
        ...

    def save(self, credentials: Credentials) -> None:
        """Replace the credentials."""
        ...

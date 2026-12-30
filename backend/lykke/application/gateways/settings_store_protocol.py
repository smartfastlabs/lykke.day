"""Protocols for where the settings and the login code are kept."""

from typing import Protocol

from lykke.domain.value_objects import LoginCode, UserSettings


class UserSettingsStoreProtocol(Protocol):
    """Keeps the settings."""

    def get(self) -> UserSettings:
        """Get the settings, or the defaults if nothing was ever changed."""
        ...

    def save(self, user_settings: UserSettings) -> None:
        """Replace the settings."""
        ...


class LoginCodeStoreProtocol(Protocol):
    """Keeps the one code that can sign a device in."""

    def get(self) -> LoginCode | None:
        """Get the code, or None if there isn't one."""
        ...

    def save(self, login_code: LoginCode) -> None:
        """Replace the code. The one before stops working."""
        ...

    def remove(self) -> bool:
        """Remove the code. False if it was already gone, so only one caller gets True."""
        ...

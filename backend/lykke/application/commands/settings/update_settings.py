"""Command to change some of the settings."""

from dataclasses import dataclass

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.settings_store_protocol import SettingsStoreProtocol
from lykke.domain.value_objects import Settings, SettingsUpdate


@dataclass(frozen=True)
class UpdateSettingsCommand(Command):
    """Command to change some of the settings."""

    update: SettingsUpdate


class UpdateSettingsHandler(BaseCommandHandler[UpdateSettingsCommand, Settings]):
    """Changes the settings that are in the update, and leaves the rest alone."""

    settings_store: SettingsStoreProtocol

    async def handle(self, command: UpdateSettingsCommand) -> Settings:
        """Update the settings, and return all of them."""
        # Read again, because self.settings may be out of date by now.
        updated = command.update.merge(self.settings_store.get())
        self.settings_store.save(updated)
        return updated

from lykke.core.utils.serialization import dataclass_to_json_dict
from lykke.domain.value_objects import Settings
from lykke.infrastructure.database.tables import settings_tbl

from .single_row import read_single_row, write_single_row


class SettingsRepository:
    """Stores the settings, of which there is one set."""

    async def get(self) -> Settings:
        """Get the settings, or the defaults if nothing was ever changed."""
        row = await read_single_row(settings_tbl)
        return Settings.from_dict(row["data"] if row else None)

    async def save(self, settings: Settings) -> None:
        """Replace the settings."""
        await write_single_row(settings_tbl, data=dataclass_to_json_dict(settings))

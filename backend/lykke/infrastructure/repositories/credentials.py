from lykke.domain.value_objects import Credentials
from lykke.infrastructure.database.tables import credentials_tbl

from .single_row import read_single_row, write_single_row


class CredentialsRepository:
    """Stores what the password is checked against."""

    async def get(self) -> Credentials | None:
        """Get the credentials, or None if Lykke isn't set up yet."""
        row = await read_single_row(credentials_tbl)
        return Credentials(hashed_password=row["hashed_password"]) if row else None

    async def save(self, credentials: Credentials) -> None:
        """Replace the credentials."""
        await write_single_row(
            credentials_tbl, hashed_password=credentials.hashed_password
        )

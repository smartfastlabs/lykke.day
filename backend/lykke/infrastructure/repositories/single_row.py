"""Reading and writing tables that only ever have one row."""

from datetime import UTC, datetime
from typing import Any

from sqlalchemy import FromClause, Table, select
from sqlalchemy.dialects.sqlite import insert

from lykke.infrastructure.database.transaction import open_connection

_ID = 1


async def read_single_row(table: FromClause) -> dict[str, Any] | None:
    """Read the row, or None if it was never written."""
    async with open_connection() as conn:
        row = (await conn.execute(select(table))).mappings().first()
    return None if row is None else dict(row)


async def write_single_row(table: Table, **values: Any) -> None:
    """Write the row, replacing what was there."""
    values["updated_at"] = datetime.now(UTC)
    stmt = (
        insert(table)
        .values(id=_ID, **values)
        .on_conflict_do_update(index_elements=["id"], set_=values)
    )
    async with open_connection(for_write=True) as conn:
        await conn.execute(stmt)

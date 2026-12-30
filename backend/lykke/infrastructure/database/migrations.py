"""Bringing a database up to the current schema from Python."""

from pathlib import Path

from alembic.config import Config
from sqlalchemy import inspect, text

from alembic import command

from .utils import get_engine

_SCRIPTS = Path(__file__).resolve().parents[3] / "alembic"


def migrate_to(revision: str = "head") -> None:
    """Run every migration up to a revision. Can't be called from an event loop."""
    config = Config()  # without alembic.ini, so it doesn't log every step
    config.set_main_option("script_location", str(_SCRIPTS))
    command.upgrade(config, revision)


async def has_table(name: str) -> bool:
    """Whether a table exists, whichever version the schema is at."""
    async with get_engine().connect() as conn:
        return await conn.run_sync(lambda c: inspect(c).has_table(name))


async def has_users() -> bool:
    """Whether anybody's data is in here, whichever version the schema is at."""
    if not await has_table("users"):
        return False
    async with get_engine().connect() as conn:
        result = await conn.execute(text("SELECT id FROM users LIMIT 1"))
        return result.first() is not None

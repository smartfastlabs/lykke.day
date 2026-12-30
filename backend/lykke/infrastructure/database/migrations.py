"""Bringing the database up to the current schema from Python."""

from pathlib import Path

from alembic.config import Config

from alembic import command

_SCRIPTS = Path(__file__).resolve().parents[3] / "alembic"


def migrate() -> None:
    """Run every migration that hasn't run yet, creating the database if needed."""
    config = Config()  # without alembic.ini, so it doesn't log every step
    config.set_main_option("script_location", str(_SCRIPTS))
    command.upgrade(config, "head")

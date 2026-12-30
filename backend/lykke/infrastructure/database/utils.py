"""Database engine management."""

import sqlite3
from functools import lru_cache
from pathlib import Path
from typing import Any

from sqlalchemy import Connection, NullPool, event
from sqlalchemy.ext.asyncio import AsyncEngine, create_async_engine

from lykke.core.config import app_config

# How long to wait for somebody else who is saving, such as the command line.
_BUSY_TIMEOUT_SECONDS = 30

# These freeze for good when one connection opens while another closes.
# https://sqlite.org/releaselog/3_51_2.html
_BROKEN_SQLITE_VERSIONS = ("3.51.0", "3.51.1")


def prepare_database_file() -> Path:
    """Make sure the database's file exists, and that only its owner can read it."""
    if sqlite3.sqlite_version in _BROKEN_SQLITE_VERSIONS:
        raise SystemExit(
            f"Lykke can't use SQLite {sqlite3.sqlite_version}, which has a bug that makes "
            "it freeze. Install a newer one. With Homebrew: brew upgrade sqlite"
        )
    path = app_config.data_dir / "lykke.db"
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.touch(mode=0o600)
    return path


def _configure(dbapi_connection: Any, _record: object) -> None:
    # Let the begin event below decide how a transaction starts, rather than the driver.
    dbapi_connection.isolation_level = None
    cursor = dbapi_connection.cursor()
    # With a write-ahead log, reading goes on while somebody else is saving.
    cursor.execute("PRAGMA journal_mode = WAL")
    cursor.execute("PRAGMA foreign_keys = ON")
    cursor.close()


def _begin(connection: Connection) -> None:
    mode = connection.get_execution_options().get("begin", "DEFERRED")
    connection.exec_driver_sql(f"BEGIN {mode}")


@lru_cache(maxsize=1)
def _create_engine(path: Path) -> AsyncEngine:
    engine = create_async_engine(
        f"sqlite+aiosqlite:///{path}",
        # Opening a file is quick, and connections can't move between event loops.
        poolclass=NullPool,
        connect_args={"timeout": _BUSY_TIMEOUT_SECONDS},
        echo=app_config.DEBUG,
    )
    event.listen(engine.sync_engine, "connect", _configure)
    event.listen(engine.sync_engine, "begin", _begin)
    return engine


def get_engine() -> AsyncEngine:
    """Get the database engine, for reading."""
    return _create_engine(prepare_database_file())


def get_write_engine() -> AsyncEngine:
    """Get the database engine, for anything that saves.

    Its transactions wait for their turn right away. If they only did so once they have
    something to save, what they read before that could be outdated, and SQLite would
    refuse to save it.
    """
    return get_engine().execution_options(begin="IMMEDIATE")

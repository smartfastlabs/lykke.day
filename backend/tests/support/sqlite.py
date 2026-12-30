"""Looking at a database, and changing it, without going through Lykke."""

import sqlite3
from contextlib import closing
from pathlib import Path


def read(database: Path, query: str) -> list[tuple]:
    with closing(sqlite3.connect(database)) as conn:
        return conn.execute(query).fetchall()


def write(database: Path, statement: str) -> None:
    with closing(sqlite3.connect(database)) as conn, conn:
        conn.execute(statement)

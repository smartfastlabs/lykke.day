"""A fresh database for every run.

Databases are never committed. An empty one is migrated from nothing and kept until the
migrations change; each run gets a copy, which the flow's seed() then fills.
"""

import hashlib
import os
import shutil
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
CACHE = Path(__file__).parent / ".cache"


def _migrations_hash() -> str:
    digest = hashlib.sha256()
    for path in sorted((BACKEND / "alembic").rglob("*.py")):
        digest.update(path.name.encode() + path.read_bytes())
    return digest.hexdigest()[:12]


def _migrate(data_dir: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND,
        env={**os.environ, "ENV_FILE": ".env.test", "DATA_DIR": str(data_dir)},
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"Migrating an empty database failed:\n{result.stderr[-3000:]}"
        )


def create_database(data_dir: Path) -> None:
    """Fill a new data folder with an empty database."""
    base = CACHE / f"empty-{_migrations_hash()}"
    if not base.exists():
        CACHE.mkdir(exist_ok=True)
        unfinished = CACHE / "unfinished"
        shutil.rmtree(unfinished, ignore_errors=True)
        _migrate(unfinished)
        unfinished.rename(base)

    data_dir.mkdir()
    # Unlike copying the file, this includes what is still in a write-ahead log.
    with (
        closing(sqlite3.connect(base / "lykke.db")) as source,
        closing(sqlite3.connect(data_dir / "lykke.db")) as run,
    ):
        source.backup(run)

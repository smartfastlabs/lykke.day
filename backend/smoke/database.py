"""A fresh database for every run.

Databases are never committed. An empty one is migrated from nothing and kept until the
migrations change; each run gets a copy, which the flow's seed() then fills.
"""

import hashlib
import os
import sqlite3
import subprocess
import sys
from contextlib import closing
from pathlib import Path

BACKEND = Path(__file__).resolve().parents[1]
CACHE = Path(__file__).parent / ".cache"
# These can hang for good when one connection opens while another closes, which Lykke
# does all the time. See https://sqlite.org/releaselog/3_51_2.html
_BROKEN_SQLITE = {(3, 51, 0), (3, 51, 1)}


def _migrations_hash() -> str:
    digest = hashlib.sha256()
    for path in sorted((BACKEND / "alembic").rglob("*.py")):
        digest.update(path.name.encode() + path.read_bytes())
    return digest.hexdigest()[:12]


def _migrate(path: Path) -> None:
    result = subprocess.run(
        [sys.executable, "-m", "alembic", "upgrade", "head"],
        cwd=BACKEND,
        env={**os.environ, "ENV_FILE": ".env.test", "DATABASE_PATH": str(path)},
        capture_output=True,
        text=True,
        check=False,
    )
    if result.returncode:
        raise RuntimeError(
            f"Migrating an empty database failed:\n{result.stderr[-3000:]}"
        )


def create_database(run_dir: Path) -> Path:
    """Create this run's database, and return where it is."""
    if sqlite3.sqlite_version_info in _BROKEN_SQLITE:
        raise RuntimeError(
            f"SQLite {sqlite3.sqlite_version} has a bug that makes Lykke hang. Upgrade "
            "it, with `brew upgrade sqlite` if Python came from Homebrew"
        )
    base = CACHE / f"empty-{_migrations_hash()}.db"
    if not base.exists():
        CACHE.mkdir(exist_ok=True)
        unfinished = base.with_suffix(".tmp")
        unfinished.unlink(missing_ok=True)
        _migrate(unfinished)
        unfinished.rename(base)

    path = run_dir / "lykke.db"
    # Unlike copying the file, this includes what is still in a write-ahead log.
    with (
        closing(sqlite3.connect(base)) as source,
        closing(sqlite3.connect(path)) as run,
    ):
        source.backup(run)
    return path

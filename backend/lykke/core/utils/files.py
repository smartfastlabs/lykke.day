"""Helpers for the files that Lykke keeps next to its database."""

import os
import tempfile
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path


def read_file(path: Path) -> str | None:
    """Get what's in a file, or None if there is no file."""
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def replace_file(path: Path, content: str) -> None:
    """Replace a file in one go, so that nobody ever reads half of it."""
    path = path.resolve()  # keeps a symbolic link in place
    with _temporary_file(path, content) as temporary:
        temporary.replace(path)


def create_file(path: Path, content: str) -> bool:
    """Make a file in one go. If it's already there, leave it alone and return False."""
    with _temporary_file(path, content) as temporary:
        try:
            path.hardlink_to(temporary)
        except FileExistsError:
            return False
    return True


@contextmanager
def _temporary_file(path: Path, content: str) -> Iterator[Path]:
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Only its owner can read a file made this way.
    handle, name = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    temporary = Path(name)
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        yield temporary
    finally:
        temporary.unlink(missing_ok=True)

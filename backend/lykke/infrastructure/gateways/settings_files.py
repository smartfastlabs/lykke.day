"""The settings and the password's hash, as files next to the database.

They are read every time, so changing one by hand works while Lykke runs.
"""

import json
import os
import re
import tempfile
from dataclasses import fields
from pathlib import Path
from typing import Any

import yaml

from lykke.core.config import settings as config
from lykke.core.exceptions import InvalidFileError
from lykke.core.utils.serialization import dataclass_to_json_dict
from lykke.domain.value_objects import Credentials, Settings

_HEADER = (
    "# How Lykke works for you. Change it here or in the app.\n"
    "# The app rewrites this file, so comments you add won't last.\n\n"
)


class _Loader(yaml.SafeLoader):
    """Reads 12:30 as text. By itself, YAML makes that 750, as in minutes."""


_TIME = ("tag:yaml.org,2002:str", re.compile(r"^\d{1,2}(:\d{2}){1,2}$"))
_Loader.yaml_implicit_resolvers = {
    first: [_TIME, *resolvers] if first and first in "0123456789" else resolvers
    for first, resolvers in yaml.SafeLoader.yaml_implicit_resolvers.items()
}


def _read(path: Path) -> str | None:
    try:
        return path.read_text(encoding="utf-8")
    except FileNotFoundError:
        return None


def _write(path: Path, content: str) -> None:
    """Replace a file in one go, so that nobody ever reads half of it."""
    path = path.resolve()  # keeps a symbolic link in place
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    # Only its owner can read a file made this way.
    handle, temporary = tempfile.mkstemp(dir=path.parent, prefix=f".{path.name}.")
    try:
        with os.fdopen(handle, "w", encoding="utf-8") as file:
            file.write(content)
            file.flush()
            os.fsync(file.fileno())
        Path(temporary).replace(path)
    except BaseException:
        Path(temporary).unlink(missing_ok=True)
        raise


def _check(data: Any, known: set[str]) -> dict[str, Any]:
    """Refuse what would otherwise be ignored, and lost the next time it's saved."""
    if not isinstance(data, dict):
        raise ValueError("it should be a list of names and values")
    if unknown := sorted(str(key) for key in data if key not in known):
        raise ValueError(f"unknown: {', '.join(unknown)}")
    return data


class SettingsFile:
    """Keeps the settings in settings.yaml."""

    @property
    def _path(self) -> Path:
        return config.data_dir / "settings.yaml"

    def get(self) -> Settings:
        """Get the settings, or the defaults if nothing was ever changed."""
        content = _read(self._path)
        if content is None:
            return Settings()
        try:
            data = yaml.load(content, _Loader)  # noqa: S506 - based on SafeLoader
            data = _check(data or {}, {field.name for field in fields(Settings)})
            settings = Settings.from_dict(data)
            if data.get("morning_overview_time") and not settings.morning_overview_time:
                raise ValueError("morning_overview_time should look like 07:30")
        except (yaml.YAMLError, ValueError, TypeError, AttributeError) as error:
            raise InvalidFileError(f"Can't read {self._path}: {error}") from error
        return settings

    def save(self, settings: Settings) -> None:
        """Replace the settings."""
        content = yaml.safe_dump(
            dataclass_to_json_dict(settings), sort_keys=False, allow_unicode=True
        )
        _write(self._path, _HEADER + content)


class CredentialsFile:
    """Keeps what the password is checked against in credentials.json."""

    @property
    def _path(self) -> Path:
        return config.data_dir / "credentials.json"

    def get(self) -> Credentials | None:
        """Get the credentials, or None if Lykke isn't set up yet."""
        content = _read(self._path)
        if content is None:
            return None
        try:
            return Credentials(**_check(json.loads(content), {"hashed_password"}))
        except (ValueError, TypeError) as error:
            raise InvalidFileError(f"Can't read {self._path}: {error}") from error

    def save(self, credentials: Credentials) -> None:
        """Replace the credentials."""
        content = json.dumps(dataclass_to_json_dict(credentials), indent=2)
        _write(self._path, content + "\n")

"""The settings, the password's hash and Lykke's own keys, as files next to the database.

They are read every time, so changing one by hand works while Lykke runs.
"""

import json
import os
import re
import tempfile
from dataclasses import asdict, dataclass, fields
from pathlib import Path
from typing import Any

import yaml
from cryptography.fernet import Fernet
from webpush.vapid import VAPID  # type: ignore

from lykke.core.config import app_config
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
        return app_config.data_dir / "settings.yaml"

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
        return app_config.data_dir / "credentials.json"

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


@dataclass(frozen=True, kw_only=True)
class Keys:
    """What Lykke signs and encrypts with."""

    # Shows push services that notifications come from here, both as PEM.
    push_private_key: str
    push_public_key: str
    # Encrypts brain dumps.
    brain_dump_key: str


class KeysFile:
    """Keeps the keys that Lykke makes for itself in keys.json.

    With other keys, devices have to subscribe to notifications again and earlier brain
    dumps can't be read.
    """

    @property
    def _path(self) -> Path:
        return app_config.data_dir / "keys.json"

    def get(self) -> Keys:
        """Get the keys, and make them the first time. Those in .env come first."""
        from_env = {}
        if app_config.VAPID_SECRET_KEY and app_config.VAPID_PUBLIC_KEY:
            from_env["push_private_key"] = app_config.VAPID_SECRET_KEY
            from_env["push_public_key"] = app_config.VAPID_PUBLIC_KEY
        if app_config.BRAIN_DUMP_ENCRYPTION_KEY:
            from_env["brain_dump_key"] = app_config.BRAIN_DUMP_ENCRYPTION_KEY

        names = {field.name for field in fields(Keys)}
        if from_env.keys() == names:
            return Keys(**from_env)

        content = _read(self._path)
        if content is None:
            keys = self._make()
            _write(self._path, json.dumps(asdict(keys), indent=2) + "\n")
        else:
            try:
                keys = Keys(**_check(json.loads(content), names))
            except (ValueError, TypeError) as error:
                raise InvalidFileError(f"Can't read {self._path}: {error}") from error
        return Keys(**{**asdict(keys), **from_env})

    @staticmethod
    def _make() -> Keys:
        private_key, public_key, _ = VAPID.generate_keys()
        return Keys(
            push_private_key=private_key.decode(),
            push_public_key=public_key.decode(),
            brain_dump_key=Fernet.generate_key().decode(),
        )

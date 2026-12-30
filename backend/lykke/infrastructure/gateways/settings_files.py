"""The settings and the login code, as files next to the database.

They are read every time, so changing one by hand works while Lykke runs.
"""

import json
import re
from dataclasses import fields
from datetime import datetime
from pathlib import Path
from typing import Any

import yaml

from lykke.core.config import app_config
from lykke.core.exceptions import InvalidFileError
from lykke.core.utils.files import read_file, replace_file
from lykke.core.utils.serialization import dataclass_to_json_dict
from lykke.domain.value_objects import LoginCode, UserSettings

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


def _check(data: Any, known: set[str]) -> dict[str, Any]:
    """Refuse what would otherwise be ignored, and lost the next time it's saved."""
    if not isinstance(data, dict):
        raise ValueError("it should be a list of names and values")
    if unknown := sorted(str(key) for key in data if key not in known):
        raise ValueError(f"unknown: {', '.join(unknown)}")
    return data


class UserSettingsFile:
    """Keeps the settings in settings.yaml."""

    @property
    def _path(self) -> Path:
        return app_config.data_dir / "settings.yaml"

    def get(self) -> UserSettings:
        """Get the settings, or the defaults if nothing was ever changed."""
        content = read_file(self._path)
        if content is None:
            return UserSettings()
        try:
            data = yaml.load(content, _Loader)  # noqa: S506 - based on SafeLoader
            data = _check(data or {}, {field.name for field in fields(UserSettings)})
            user_settings = UserSettings.from_dict(data)
            if (
                data.get("morning_overview_time")
                and not user_settings.morning_overview_time
            ):
                raise ValueError("morning_overview_time should look like 07:30")
        except (yaml.YAMLError, ValueError, TypeError, AttributeError) as error:
            raise InvalidFileError(f"Can't read {self._path}: {error}") from error
        return user_settings

    def is_saved(self) -> bool:
        """Whether there are settings, which there are once Lykke is set up."""
        return self._path.exists()

    def save(self, user_settings: UserSettings) -> None:
        """Replace the settings."""
        content = yaml.safe_dump(
            dataclass_to_json_dict(user_settings), sort_keys=False, allow_unicode=True
        )
        replace_file(self._path, _HEADER + content)


class LoginCodeFile:
    """Keeps the code that signs the next device in, in login-code.json.

    `make login` makes codes in another process than the one that checks them.
    """

    @property
    def _path(self) -> Path:
        return app_config.data_dir / "login-code.json"

    def get(self) -> LoginCode | None:
        """Get the code, or None if there isn't one."""
        try:
            data = json.loads(read_file(self._path) or "{}")
            expires_at = datetime.fromisoformat(data["expires_at"])
            if expires_at.tzinfo is None:
                return None
            return LoginCode(code_hash=str(data["code_hash"]), expires_at=expires_at)
        except ValueError, TypeError, KeyError:
            # Nothing is lost with a damaged one: the next code replaces it.
            return None

    def save(self, login_code: LoginCode) -> None:
        """Replace the code. The one before stops working."""
        content = json.dumps(dataclass_to_json_dict(login_code), indent=2)
        replace_file(self._path, content + "\n")

    def remove(self) -> bool:
        """Remove the code. False if it was already gone, so only one caller gets True."""
        try:
            self._path.unlink()
        except FileNotFoundError:
            return False
        return True

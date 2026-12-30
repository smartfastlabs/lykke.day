"""The keys that Lykke makes for itself, in keys.json next to the database."""

import json
from pathlib import Path
from typing import Any

from cryptography.fernet import Fernet
from pydantic.fields import FieldInfo
from pydantic_settings import PydanticBaseSettingsSource
from webpush.vapid import VAPID  # type: ignore

from lykke.core.exceptions import InvalidFileError
from lykke.core.utils.files import create_file, read_file

# What each key is called in the file.
_NAMES = {
    "VAPID_SECRET_KEY": "push_private_key",
    "VAPID_PUBLIC_KEY": "push_public_key",
    "BRAIN_DUMP_ENCRYPTION_KEY": "brain_dump_key",
}


class KeysFileSource(PydanticBaseSettingsSource):
    """Gives AppConfig the keys that aren't in .env, and makes them the first time.

    With other keys, devices have to subscribe to notifications again and earlier brain
    dumps can't be read.
    """

    def get_field_value(
        self, field: FieldInfo, field_name: str
    ) -> tuple[Any, str, bool]:
        """Not used, because __call__ gives all of them at once."""
        _ = field
        return None, field_name, False

    def __call__(self) -> dict[str, Any]:
        """Get the keys, unless the sources before this one have all of them."""
        if self.current_state.keys() >= _NAMES.keys():
            return {}
        data_dir = self.current_state.get(
            "DATA_DIR", self.settings_cls.model_fields["DATA_DIR"].default
        )
        path = Path(data_dir).expanduser() / "keys.json"
        content = read_file(path)
        if content is None:
            create_file(path, json.dumps(_make_keys(), indent=2) + "\n")
            # Something else that started at the same time may have been first.
            content = path.read_text(encoding="utf-8")
        return _parse(path, content)


def _make_keys() -> dict[str, str]:
    secret_key, public_key, _ = VAPID.generate_keys()
    return {
        "push_private_key": secret_key.decode(),
        "push_public_key": public_key.decode(),
        "brain_dump_key": Fernet.generate_key().decode(),
    }


def _parse(path: Path, content: str) -> dict[str, str]:
    try:
        keys = json.loads(content)
    except ValueError as error:
        raise InvalidFileError(f"Can't read {path}: {error}") from error
    if (
        not isinstance(keys, dict)
        or keys.keys() != set(_NAMES.values())
        or not all(isinstance(key, str) and key for key in keys.values())
    ):
        raise InvalidFileError(
            f"Can't read {path}: it should have {', '.join(_NAMES.values())}"
        )
    return {field: keys[name] for field, name in _NAMES.items()}

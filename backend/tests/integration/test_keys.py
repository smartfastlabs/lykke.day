"""The keys that Lykke makes for itself."""

import base64
from datetime import date

import pytest

from lykke.core.config import app_config
from lykke.core.exceptions import InvalidFileError
from lykke.domain.entities import BrainDumpEntity
from lykke.infrastructure.gateways import WebPushGateway
from lykke.infrastructure.gateways.settings_files import KeysFile
from lykke.infrastructure.repositories import BrainDumpRepository


@pytest.fixture(autouse=True)
def _new_install(monkeypatch: pytest.MonkeyPatch) -> None:
    """Without the test keys, like when Lykke is started for the first time."""
    for name in ("VAPID_SECRET_KEY", "VAPID_PUBLIC_KEY", "BRAIN_DUMP_ENCRYPTION_KEY"):
        monkeypatch.setattr(app_config, name, "")


def test_keys_are_made_once() -> None:
    keys = KeysFile().get()

    assert KeysFile().get() == keys
    path = app_config.data_dir / "keys.json"
    assert path.stat().st_mode & 0o077 == 0


def test_keys_in_env_come_first(monkeypatch: pytest.MonkeyPatch) -> None:
    keys = KeysFile().get()

    monkeypatch.setattr(app_config, "BRAIN_DUMP_ENCRYPTION_KEY", "mine")

    assert KeysFile().get().brain_dump_key == "mine"
    assert KeysFile().get().push_private_key == keys.push_private_key


def test_a_damaged_file_is_not_replaced() -> None:
    path = app_config.data_dir / "keys.json"
    path.write_text("{")

    with pytest.raises(InvalidFileError):
        KeysFile().get()

    assert path.read_text() == "{"


def test_browsers_get_an_uncompressed_point() -> None:
    key = WebPushGateway().get_application_server_key()

    raw = base64.urlsafe_b64decode(key + "=" * (-len(key) % 4))
    assert len(raw) == 65
    assert raw[0] == 4


@pytest.mark.asyncio
async def test_brain_dumps_can_be_read_back() -> None:
    brain_dump = BrainDumpEntity(date=date(2026, 3, 10), text="Call the plumber")

    await BrainDumpRepository().put(brain_dump)

    assert (await BrainDumpRepository().get(brain_dump.id)).text == "Call the plumber"

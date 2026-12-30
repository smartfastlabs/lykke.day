"""How Lykke is run, and the keys it makes for itself."""

import base64
import json
import multiprocessing
from datetime import date
from pathlib import Path

import pytest
from pydantic import ValidationError

from lykke.core.config import AppConfig, app_config
from lykke.core.exceptions import InvalidFileError
from lykke.domain.entities import BrainDumpEntity
from lykke.infrastructure.repositories import BrainDumpRepository

_KEYS = ("VAPID_SECRET_KEY", "VAPID_PUBLIC_KEY", "BRAIN_DUMP_ENCRYPTION_KEY")


@pytest.fixture(autouse=True)
def _no_environment(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    for name in _KEYS:
        monkeypatch.delenv(name, raising=False)
    monkeypatch.setenv("DATA_DIR", str(tmp_path))


def _load() -> AppConfig:
    """Start without a .env, like a new install."""
    return AppConfig(_env_file=None)


def _load_keys(_: int) -> list[str]:
    config = _load()
    return [getattr(config, name) for name in _KEYS]


def test_it_cant_be_changed() -> None:
    with pytest.raises(ValidationError, match="frozen"):
        app_config.DEBUG = True


def test_keys_are_made_once(tmp_path: Path) -> None:
    config = _load()

    assert all(getattr(config, name) for name in _KEYS)
    assert _load() == config
    assert (tmp_path / "keys.json").stat().st_mode & 0o077 == 0
    assert [path.name for path in tmp_path.glob("*keys.json*")] == ["keys.json"]


def test_a_file_from_before_still_works(tmp_path: Path) -> None:
    (tmp_path / "keys.json").write_text(
        json.dumps(
            {
                "push_private_key": app_config.VAPID_SECRET_KEY,
                "push_public_key": app_config.VAPID_PUBLIC_KEY,
                "brain_dump_key": "from before",
            }
        )
    )

    config = _load()

    assert config.VAPID_SECRET_KEY == app_config.VAPID_SECRET_KEY
    assert config.BRAIN_DUMP_ENCRYPTION_KEY == "from before"


def test_starting_twice_at_once_gives_the_same_keys() -> None:
    with multiprocessing.get_context("fork").Pool(8) as pool:
        loaded = pool.map(_load_keys, range(32), chunksize=1)

    assert all(keys == loaded[0] for keys in loaded)


def test_keys_in_env_come_first(monkeypatch: pytest.MonkeyPatch) -> None:
    made = _load()

    monkeypatch.setenv("BRAIN_DUMP_ENCRYPTION_KEY", "mine")
    monkeypatch.setenv("VAPID_SECRET_KEY", "")

    config = _load()
    assert config.BRAIN_DUMP_ENCRYPTION_KEY == "mine"
    assert config.VAPID_SECRET_KEY == made.VAPID_SECRET_KEY


def test_no_file_is_made_when_env_has_every_key(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    for name in _KEYS:
        monkeypatch.setenv(name, getattr(app_config, name))

    _load()

    assert not (tmp_path / "keys.json").exists()


@pytest.mark.parametrize("content", ["{", "[]", "{}", '{"push_private_key": "secret"}'])
def test_a_damaged_file_is_not_replaced(tmp_path: Path, content: str) -> None:
    path = tmp_path / "keys.json"
    path.write_text(content)

    with pytest.raises(InvalidFileError, match=r"keys\.json"):
        _load()

    assert path.read_text() == content


def test_push_keys_have_to_belong_together(monkeypatch: pytest.MonkeyPatch) -> None:
    _load()
    monkeypatch.setenv("VAPID_SECRET_KEY", app_config.VAPID_SECRET_KEY)

    with pytest.raises(ValidationError, match="don't belong together"):
        _load()


def test_a_mistake_shows_no_keys() -> None:
    with pytest.raises(ValidationError, match="should be keys in PEM") as error:
        AppConfig(
            _env_file=None, BRAIN_DUMP_ENCRYPTION_KEY="secret", VAPID_SECRET_KEY="wrong"
        )

    assert "secret" not in str(error.value)


def test_printing_it_shows_no_keys(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("ANTHROPIC_API_KEY", "anthropic-secret")
    monkeypatch.setenv("OPENAI_API_KEY", "openai-secret")

    text = repr(_load())

    assert "DATA_DIR" in text
    assert "KEY-----" not in text
    assert "secret" not in text
    assert "BRAIN_DUMP" not in text


def test_browsers_get_an_uncompressed_point() -> None:
    key = app_config.application_server_key

    raw = base64.urlsafe_b64decode(key + "=" * (-len(key) % 4))
    assert len(raw) == 65
    assert raw[0] == 4


@pytest.mark.asyncio
async def test_brain_dumps_can_be_read_back() -> None:
    brain_dump = BrainDumpEntity(date=date(2026, 3, 10), text="Call the plumber")

    await BrainDumpRepository().put(brain_dump)

    assert (await BrainDumpRepository().get(brain_dump.id)).text == "Call the plumber"

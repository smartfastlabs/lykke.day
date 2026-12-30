"""The commands behind `make setup`, `make reset-password` and `make devices`."""

from lykke.core.config import app_config
from lykke.infrastructure.gateways import UserSettingsFile
from lykke.presentation.cli import __main__ as cli
from tests.support.sqlite import read


def test_commands_need_setup_first(database, capsys):
    for command in (["reset-password", "--yes"], ["devices"], ["devices", "remove", "a"]):
        assert cli.main(command) == 1
        assert "Run `make setup` first" in capsys.readouterr().err


def test_setup_only_works_once(database, capsys):
    assert cli.main(["setup", "--name", "Sam"]) == 0
    assert "Password: " in capsys.readouterr().out

    assert cli.main(["setup", "--name", "Eve"]) == 1
    assert "already set up" in capsys.readouterr().err
    assert UserSettingsFile().get().name == "Sam"

    assert cli.main(["reset-password", "--yes"]) == 0
    assert cli.main(["devices"]) == 0
    assert "No devices are signed in" in capsys.readouterr().out


def test_setup_creates_files_only_their_owner_can_read(tmp_path, monkeypatch):
    folder = tmp_path / "new"
    monkeypatch.setitem(vars(app_config), "DATA_DIR", folder)

    assert cli.main(["setup", "--name", "Sam"]) == 0
    assert read(folder / "lykke.db", "PRAGMA journal_mode") == [("wal",)]
    assert folder.stat().st_mode & 0o777 == 0o700
    for name in ("lykke.db", "settings.yaml", "credentials.json"):
        assert (folder / name).stat().st_mode & 0o777 == 0o600


def test_a_mistake_in_the_settings_is_explained(tmp_path, capsys):
    (tmp_path / "settings.yaml").write_text("timezon: UTC")

    assert cli.main(["setup"]) == 1
    assert "settings.yaml: unknown: timezon" in capsys.readouterr().err

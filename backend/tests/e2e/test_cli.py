"""The commands behind `make setup`, `make reset-password` and `make devices`."""

from lykke.core.config import settings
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
    assert read(database, "SELECT data ->> 'name' FROM settings") == [("Sam",)]

    assert cli.main(["reset-password", "--yes"]) == 0
    assert cli.main(["devices"]) == 0
    assert "No devices are signed in" in capsys.readouterr().out


def test_setup_creates_a_database_only_its_owner_canread(tmp_path, monkeypatch):
    path = tmp_path / "new" / "lykke.db"
    monkeypatch.setattr(settings, "DATABASE_PATH", path)

    assert cli.main(["setup", "--name", "Sam"]) == 0
    assert read(path, "PRAGMA journal_mode") == [("wal",)]
    assert path.parent.stat().st_mode & 0o777 == 0o700
    assert path.stat().st_mode & 0o777 == 0o600

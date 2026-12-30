"""The commands behind `make setup`, `make login`, `make devices` and `make sign-out-all`."""

import re

import pytest

from lykke.core.config import app_config
from lykke.infrastructure.gateways import LoginCodeFile, UserSettingsFile
from lykke.presentation.cli import __main__ as cli
from tests.support.sqlite import read

CODE = re.compile(r"^  (\w{4}-\w{4})$", re.MULTILINE)


@pytest.mark.parametrize(
    "command",
    [["login"], ["sign-out-all", "--yes"], ["devices"], ["devices", "remove", "a"]],
)
def test_commands_need_setup_first(capsys, command):
    assert cli.main(command) == 1
    assert "Run `make setup` first" in capsys.readouterr().err


def test_setup_can_be_repeated(capsys):
    assert cli.main(["setup", "--name", "Sam"]) == 0
    [first] = CODE.findall(capsys.readouterr().out)

    assert cli.main(["setup", "--name", "Kim"]) == 0
    [second] = CODE.findall(capsys.readouterr().out)
    assert first != second
    assert UserSettingsFile().get().name == "Kim"


def test_login_shows_only_a_code_when_no_other_device_can_open_lykke(
    capsys, monkeypatch
):
    monkeypatch.setitem(vars(app_config), "WEB_DOMAIN", "http://localhost:8888")
    cli.main(["setup", "--name", "Sam"])
    capsys.readouterr()

    assert cli.main(["login"]) == 0
    output = capsys.readouterr().out
    assert len(CODE.findall(output)) == 1
    assert "Open http://localhost:8888 " in output
    assert "Scan" not in output


def test_login_also_shows_a_qr_code(capsys, monkeypatch):
    monkeypatch.setitem(vars(app_config), "WEB_DOMAIN", "https://lykke.example")
    cli.main(["setup", "--name", "Sam"])
    capsys.readouterr()

    assert cli.main(["login"]) == 0
    output = capsys.readouterr().out
    assert len(CODE.findall(output)) == 1
    assert "Scan this" in output
    assert "\N{FULL BLOCK}" in output or "\N{UPPER HALF BLOCK}" in output


def test_the_qr_code_sets_its_own_colors_in_a_terminal(capsys, monkeypatch):
    monkeypatch.setitem(vars(app_config), "WEB_DOMAIN", "https://lykke.example")
    cli.main(["setup", "--name", "Sam"])
    assert "\x1b[" not in capsys.readouterr().out

    monkeypatch.setattr("sys.stdout.isatty", lambda: True)
    assert cli.main(["login"]) == 0
    assert "\x1b[97;40m" in capsys.readouterr().out


def test_sign_out_all(capsys, monkeypatch):
    cli.main(["setup", "--name", "Sam"])
    monkeypatch.setattr("builtins.input", lambda _question: "n")
    assert cli.main(["sign-out-all"]) == 1
    assert LoginCodeFile().get() is not None

    assert cli.main(["sign-out-all", "--yes"]) == 0
    assert LoginCodeFile().get() is None
    assert cli.main(["devices"]) == 0
    assert "No devices are signed in" in capsys.readouterr().out


def test_setup_creates_files_only_their_owner_can_read(tmp_path, monkeypatch):
    folder = tmp_path / "new"
    monkeypatch.setitem(vars(app_config), "DATA_DIR", folder)

    assert cli.main(["setup", "--name", "Sam"]) == 0
    assert read(folder / "lykke.db", "PRAGMA journal_mode") == [("wal",)]
    assert folder.stat().st_mode & 0o777 == 0o700
    for name in ("lykke.db", "settings.yaml", "login-code.json"):
        assert (folder / name).stat().st_mode & 0o777 == 0o600


def test_a_mistake_in_the_settings_is_explained(tmp_path, capsys):
    (tmp_path / "settings.yaml").write_text("timezon: UTC")

    assert cli.main(["setup"]) == 1
    assert "settings.yaml: unknown: timezon" in capsys.readouterr().err

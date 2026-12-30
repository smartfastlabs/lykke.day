"""The commands behind `make setup`, `make reset-password` and `make devices`."""

from uuid import uuid4

import pytest
from sqlalchemy import create_engine, text

from lykke.core.config import settings
from lykke.infrastructure.database import utils as database_utils
from lykke.infrastructure.database.migrations import migrate_to
from lykke.presentation.cli import __main__ as cli


@pytest.fixture
def database(monkeypatch):
    """A new, empty database that the CLI is pointed at."""
    name = f"cli_{uuid4().hex}"
    admin = create_engine(settings.DATABASE_URL, isolation_level="AUTOCOMMIT")
    try:
        with admin.connect() as conn:
            conn.execute(text(f"CREATE DATABASE {name}"))
    except Exception:
        pytest.skip("The test database user can't create databases")
    url = f"{settings.DATABASE_URL.rsplit('/', 1)[0]}/{name}"
    monkeypatch.setattr(settings, "DATABASE_URL", url)
    monkeypatch.setattr(database_utils, "_engine", None)
    engine = create_engine(url)
    yield engine
    engine.dispose()
    with admin.connect() as conn:
        # Not WITH (FORCE): the test user isn't allowed to stop autovacuum, which can be
        # looking at this database. A plain drop waits for it.
        conn.execute(text(f"DROP DATABASE {name}"))
    admin.dispose()


def _answers(monkeypatch, *answers: str) -> None:
    remaining = list(answers)
    monkeypatch.setattr("builtins.input", lambda _: remaining.pop(0))


def test_commands_need_setup_first(database, capsys):
    for command in (["reset-password", "--yes"], ["devices"], ["devices", "remove", "a"]):
        assert cli.main(command) == 1
        assert "Run `make setup` first" in capsys.readouterr().err


def test_setup_creates_one_owner_once(database, capsys):
    assert cli.main(["setup", "--name", "Sam"]) == 0
    assert "Password: " in capsys.readouterr().out

    assert cli.main(["setup", "--name", "Eve"]) == 1
    assert "already set up" in capsys.readouterr().err
    with database.connect() as conn:
        assert conn.execute(text("SELECT name FROM users")).scalars().all() == ["Sam"]

    assert cli.main(["reset-password", "--yes"]) == 0
    assert cli.main(["devices"]) == 0
    assert "No devices are signed in" in capsys.readouterr().out


def test_setup_adopts_a_user_from_the_hosted_version(database, monkeypatch, capsys):
    migrate_to("eb7bd5ab25eb")
    keep, other = uuid4(), uuid4()
    with database.begin() as conn:
        for user_id, email, phone in (
            (keep, "sam.smith@example.com", "+15550001"),
            (other, "lead+15550002@leads.lykke.day", "+15550002"),
        ):
            conn.execute(
                text(
                    "INSERT INTO users (id, email, phone_number, hashed_password, "
                    "is_active, is_superuser, is_verified, created_at) "
                    "VALUES (:id, :email, :phone, 'old', true, false, true, now())"
                ),
                {"id": user_id, "email": email, "phone": phone},
            )

    _answers(monkeypatch, "n")
    assert cli.main(["setup"]) == 1
    with database.connect() as conn:
        assert conn.execute(text("SELECT count(email) FROM users")).scalar() == 2

    _answers(monkeypatch, "y", "")
    assert cli.main(["setup", "--user", str(keep)]) == 0
    with database.connect() as conn:
        rows = conn.execute(
            text("SELECT id, name, hashed_password IS NOT NULL FROM users")
        ).all()
    assert {tuple(row) for row in rows} == {
        (keep, "sam.smith", True),
        (other, None, False),
    }

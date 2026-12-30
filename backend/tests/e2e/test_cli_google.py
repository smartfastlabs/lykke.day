"""`make google-status`: connecting a calendar from the machine Lykke runs on."""

import json
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, HTTPServer
from urllib.parse import parse_qs, urlsplit

import pytest
from sqlalchemy import text

from lykke import cli
from lykke.infrastructure import google_sign_in
from lykke.infrastructure.gateways import google
from tests.e2e.test_cli import database  # noqa: F401
from tests.support.fake_google_calendar import FakeGoogleCalendar, http_error


class FakeGoogle:
    """Google's sign-in pages, and a browser that clicks through them."""

    def __init__(self) -> None:
        self.calendar = FakeGoogleCalendar()
        self.sign_in("me@example.com", "team@group.calendar.google.com")
        self.answer = {"code": "the-code"}
        self.asked_for: dict[str, list[str]] = {}
        self.posts: list[tuple[str, dict[str, list[str]]]] = []
        self.tokens = 0

        fake = self

        class Handler(BaseHTTPRequestHandler):
            def do_POST(self) -> None:
                body = self.rfile.read(int(self.headers["Content-Length"])).decode()
                fake.posts.append((self.path, parse_qs(body)))
                fake.tokens += 1
                payload = json.dumps(
                    {
                        "access_token": f"access-{fake.tokens}",
                        "refresh_token": f"refresh-{fake.tokens}",
                        "expires_in": 3600,
                        "token_type": "Bearer",
                        "scope": google_sign_in.SCOPES[0],
                    }
                ).encode()
                self.send_response(200)
                self.send_header("Content-Type", "application/json")
                self.end_headers()
                self.wfile.write(payload)

            def log_message(self, *_args) -> None:
                pass

        self.server = HTTPServer(("127.0.0.1", 0), Handler)
        self.url = f"http://127.0.0.1:{self.server.server_port}"
        threading.Thread(target=self.server.serve_forever, daemon=True).start()

    def sign_in(self, account: str, *others: str) -> None:
        """Choose which account the browser is signed in to."""
        self.calendar.calendars = [
            {"id": account, "summary": account, "primary": True},
            *({"id": other, "summary": other} for other in others),
        ]

    def open(self, url: str, **_kwargs) -> None:
        """Be the browser: Google sends it back to the address Lykke asked for."""
        self.asked_for = parse_qs(urlsplit(url).query)
        [back], [state] = self.asked_for["redirect_uri"], self.asked_for["state"]
        query = "&".join(f"{k}={v}" for k, v in {**self.answer, "state": state}.items())
        threading.Thread(
            target=lambda: urllib.request.urlopen(f"{back}?{query}").read()
        ).start()


@pytest.fixture
def fake_google(database, monkeypatch, tmp_path):  # noqa: F811
    fake = FakeGoogle()
    monkeypatch.setenv("OAUTHLIB_INSECURE_TRANSPORT", "1")  # the stand-in has no TLS
    monkeypatch.delenv("SSH_CONNECTION", raising=False)
    monkeypatch.setattr("webbrowser.get", lambda _=None: fake)
    monkeypatch.setattr(google, "build", lambda *_args, **_kwargs: fake.calendar)
    monkeypatch.setattr(google, "_REVOKE_URL", f"{fake.url}/revoke")
    monkeypatch.setattr(google_sign_in, "CLIENT_FILE", tmp_path / "google-client.json")
    assert cli.main(["setup", "--name", "Sam"]) == 0
    yield fake
    fake.server.shutdown()


@pytest.fixture
def client_file(fake_google, tmp_path):
    path = tmp_path / "client_secret_1.json"
    path.write_text(
        json.dumps(
            {
                "installed": {
                    "client_id": "mine",
                    "client_secret": "shh",
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": f"{fake_google.url}/token",
                }
            }
        )
    )
    return path


def _lykke_google(*args: str) -> int:
    return cli.main(["google", *args])


def _connect(*args: str) -> int:
    return _lykke_google("connect", "--port", "0", *args)


def _rows(engine, query: str) -> list[tuple]:
    with engine.connect() as conn:
        return [tuple(row) for row in conn.execute(text(query))]


CALENDARS = "SELECT platform_id, sync_enabled FROM calendars ORDER BY platform_id"


@pytest.fixture
def connected(fake_google, client_file, capsys):
    assert _lykke_google("setup", "--file", str(client_file), "--port", "0") == 0
    return fake_google


def test_setup_connects_and_imports_calendars(connected, database, capsys):  # noqa: F811
    output = capsys.readouterr().out
    assert "Connected me@example.com" in output
    assert "refresh-1" not in output

    assert connected.asked_for["scope"] == google_sign_in.SCOPES
    assert connected.asked_for["access_type"] == ["offline"]
    assert connected.asked_for["redirect_uri"][0].startswith("http://127.0.0.1:")
    [(path, exchange)] = connected.posts
    assert path == "/token"
    assert exchange["code"] == ["the-code"]
    assert exchange["code_verifier"]

    assert google_sign_in.CLIENT_FILE.stat().st_mode & 0o777 == 0o600
    assert _rows(database, CALENDARS) == [
        ("me@example.com", True),
        ("team@group.calendar.google.com", False),
    ]
    assert _rows(database, "SELECT refresh_token, client_id FROM auth_tokens") == [
        ("refresh-1", "mine")
    ]

    assert _lykke_google() == 0
    assert "me@example.com: waiting for the first sync" in capsys.readouterr().out


def test_reconnecting_makes_no_duplicates(connected, database, capsys):  # noqa: F811
    with database.begin() as conn:
        conn.execute(
            text(
                "UPDATE calendars SET name = 'Mine', sync_error = 'RECONNECT', "
                "sync_failures = 9, next_sync_at = now() + interval '1 hour', "
                "sync_token = 'keep' WHERE sync_enabled"
            )
        )
    assert _lykke_google() == 0
    assert "Mine: needs `make google-connect`" in capsys.readouterr().out

    assert _connect() == 0

    assert "Reconnected me@example.com" in capsys.readouterr().out
    assert _rows(database, "SELECT refresh_token FROM auth_tokens") == [("refresh-2",)]
    assert len(_rows(database, CALENDARS)) == 2
    assert _rows(
        database,
        "SELECT name, sync_error, sync_failures, next_sync_at, sync_token "
        "FROM calendars WHERE sync_enabled",
    ) == [("Mine", None, 0, None, "keep")]


def test_a_second_account_leaves_the_first_alone(connected, database):  # noqa: F811
    with database.begin() as conn:
        conn.execute(text("UPDATE calendars SET sync_enabled = true"))
    connected.sign_in("work@example.org", "team@group.calendar.google.com")

    assert _connect() == 0

    assert _rows(
        database,
        "SELECT platform_id, refresh_token FROM calendars "
        "JOIN auth_tokens ON auth_tokens.id = auth_token_id ORDER BY platform_id",
    ) == [
        ("me@example.com", "refresh-1"),
        ("team@group.calendar.google.com", "refresh-1"),
        ("work@example.org", "refresh-2"),
    ]


def test_disconnecting_forgets_the_sign_in(connected, database, capsys):  # noqa: F811
    assert _lykke_google("disconnect", "you@example.com", "--yes") == 1
    assert _lykke_google("disconnect", "--yes") == 0

    assert connected.posts[-1] == ("/revoke", {"token": ["refresh-1"]})
    assert _rows(database, "SELECT * FROM auth_tokens") == []
    assert [on for _, on in _rows(database, CALENDARS)] == [False, False]

    # Connecting again picks the same calendars back up.
    assert _connect() == 0
    assert len(_rows(database, CALENDARS)) == 2
    assert _rows(database, "SELECT count(*) FROM calendars WHERE auth_token_id IS NULL") == [
        (0,)
    ]


def test_disconnecting_can_remove_events_even_offline(
    connected, database, monkeypatch, capsys  # noqa: F811
):
    with database.begin() as conn:
        conn.execute(
            text(
                "INSERT INTO calendar_entry_series (id, user_id, calendar_id, name, "
                "platform_id, platform, frequency, created_at, updated_at) "
                "SELECT gen_random_uuid(), user_id, id, 'Standup', 's', 'google', "
                "'WEEKLY', now(), now() FROM calendars WHERE sync_enabled"
            )
        )
        conn.execute(
            text(
                "INSERT INTO calendar_entries (id, user_id, calendar_id, "
                "calendar_entry_series_id, name, platform_id, platform, status, "
                "starts_at, frequency, created_at, updated_at, date, day_id) "
                "SELECT gen_random_uuid(), user_id, calendar_id, id, 'Standup', 'e', "
                "'google', 'confirmed', now(), 'WEEKLY', now(), now(), now(), "
                "gen_random_uuid() FROM calendar_entry_series"
            )
        )
    monkeypatch.setattr(google, "_REVOKE_URL", "http://127.0.0.1:9/")

    assert _lykke_google("disconnect", "--yes", "--delete-events") == 0

    assert "remove Lykke's access yourself" in capsys.readouterr().out
    for table in ("calendar_entries", "calendar_entry_series", "calendars", "auth_tokens"):
        assert _rows(database, f"SELECT * FROM {table}") == []


def test_explains_what_went_wrong(fake_google, client_file, tmp_path, database, capsys):  # noqa: F811
    assert _connect() == 1
    assert "Run `make google-setup`" in capsys.readouterr().err

    web = tmp_path / "web.json"
    web.write_text(json.dumps({"web": {"client_id": "a", "client_secret": "b"}}))
    assert _lykke_google("setup", "--file", str(web)) == 1
    assert "Desktop app" in capsys.readouterr().err
    assert not google_sign_in.CLIENT_FILE.exists()

    fake_google.answer = {"error": "access_denied"}
    assert _lykke_google("setup", "--file", str(client_file), "--port", "0") == 1
    assert "Google didn't give access" in capsys.readouterr().err

    fake_google.answer = {"code": "the-code"}
    fake_google.calendar.calendars_error = http_error(403)
    assert _connect() == 1
    assert "Google Calendar API" in capsys.readouterr().err
    assert _rows(database, "SELECT * FROM auth_tokens") == []


def test_guide_accepts_a_dropped_file(fake_google, client_file, tmp_path, monkeypatch, capsys):
    folder = tmp_path / "My Downloads"
    folder.mkdir()
    moved = client_file.rename(folder / client_file.name)
    dropped = str(moved).replace(" ", "\\ ") + " "
    answers = ["", "", "", "", "", dropped]
    monkeypatch.setattr("builtins.input", lambda _: answers.pop(0))

    assert _lykke_google("setup", "--port", "0") == 0

    output = capsys.readouterr().out
    assert "In production" in output
    assert "Connected me@example.com" in output

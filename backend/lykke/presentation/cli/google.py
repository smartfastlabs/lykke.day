"""Connecting Google Calendar."""

import argparse
import os
import shlex
from contextlib import suppress
from pathlib import Path

from lykke.application.commands.google import (
    ConnectGoogleCommand,
    ConnectGoogleHandler,
    ConnectGoogleResult,
    DisconnectGoogleCommand,
    DisconnectGoogleHandler,
    SaveGoogleClientCommand,
    SaveGoogleClientHandler,
)
from lykke.application.queries.google import (
    GetGoogleStatusHandler,
    GetGoogleStatusQuery,
    GoogleAccount,
    GoogleStatus,
)
from lykke.core.exceptions import (
    BadRequestError,
    GoogleApiDisabledError,
    GoogleConnectionError,
)
from lykke.domain.entities import CalendarEntity
from lykke.domain.value_objects import CalendarSyncError

from .terminal import CliError, ask, choose, confirm, time_ago
from .wiring import get_handlers, run_async

_CALENDAR_API_URL = (
    "https://console.cloud.google.com/apis/library/calendar-json.googleapis.com"
)
_SETUP_STEPS = (
    (
        "Create a project. Any name will do, such as Lykke.",
        "https://console.cloud.google.com/projectcreate",
    ),
    (
        "Turn on the Google Calendar API. Check that your new project is selected at the\n"
        "   top, then choose Enable.",
        _CALENDAR_API_URL,
    ),
    (
        "Choose Get started and fill in the form. Name the app Lykke, use your own email\n"
        "   address, and pick External as the audience.",
        "https://console.cloud.google.com/auth/overview",
    ),
    (
        'Choose Publish app, so the status says "In production". Don\'t skip this: in\n'
        '   "Testing", Google disconnects Lykke every 7 days. Nobody else gets access, and\n'
        "   you don't need to send anything in for verification.",
        "https://console.cloud.google.com/auth/audience",
    ),
    (
        'Choose Create client, pick the application type "Desktop app", and create it.\n'
        "   Then choose Download JSON, because Google shows the secret only once.",
        "https://console.cloud.google.com/auth/clients",
    ),
)


async def _get_status() -> GoogleStatus:
    handlers = await get_handlers()
    return await handlers.query_factory.create(GetGoogleStatusHandler).handle(
        GetGoogleStatusQuery()
    )


def _find_downloaded_client() -> str | None:
    """Guess which file was just downloaded from Google."""
    downloads = Path.home() / "Downloads"
    try:
        files = sorted(
            downloads.glob("client_secret_*.json"), key=lambda f: f.stat().st_mtime
        )
    except OSError:  # macOS can keep terminals out of Downloads
        return None
    return str(files[-1]) if files else None


def _parse_dropped_path(answer: str) -> Path:
    """Read a path as typed, or as a terminal writes it when a file is dropped on it."""
    if not Path(answer).expanduser().exists():
        with suppress(ValueError):  # quotes that don't match up
            answer = "".join(shlex.split(answer)[:1]) or answer
    return Path(answer).expanduser()


def _ask_for_client_file() -> Path:
    """Explain how to make a Google client, and ask where the result is."""
    print(
        "Lykke reads your calendar with a Google client that belongs to you, so no one"
    )
    print("else is involved. Making one is free, and you only do it once.")
    for number, (step, url) in enumerate(_SETUP_STEPS, start=1):
        print(f"\n{number}. {step}\n   {url}")
        ask("   Press Enter when that's done")
    answer = ask("\nWhere is the downloaded file?", _find_downloaded_client())
    if not answer:
        raise CliError("Nothing was changed. Run `make google-setup` to continue.")
    return _parse_dropped_path(answer)


def set_up(args: argparse.Namespace) -> None:
    """Save the owner's own Google client, then connect with it."""
    run_async(get_handlers)  # before asking anything, check that Lykke is set up
    file = Path(args.file).expanduser() if args.file else _ask_for_client_file()

    async def save() -> None:
        handlers = await get_handlers()
        await handlers.create(SaveGoogleClientHandler).handle(
            SaveGoogleClientCommand(content=file.read_text())
        )

    try:
        run_async(save)
    except OSError as error:
        raise CliError(f"Can't read {file}: {error.strerror}.") from error
    except UnicodeDecodeError as error:
        raise CliError(f"{file} isn't a text file.") from error
    except BadRequestError as error:
        raise CliError(error.message) from error
    print("Saved. You can delete the downloaded file.\n")
    connect(args)


def connect(args: argparse.Namespace) -> None:
    """Sign in to a Google account, or sign in again."""
    if not run_async(_get_status).has_client:
        raise CliError("Lykke needs a Google client first. Run `make google-setup`.")

    # Over SSH, a browser would open on the wrong computer, if at all.
    open_browser = not args.no_browser and "SSH_CONNECTION" not in os.environ
    print(
        "Google will warn that it hasn't verified this app. That's expected, because the"
    )
    print('app is your own: choose Advanced, then "Go to Lykke (unsafe)".\n')
    if not open_browser:
        print(
            "If your browser is on another computer, first run this there, and keep it open:"
        )
        print(f"\n  ssh -L {args.port}:127.0.0.1:{args.port} <this machine>\n")

    async def sign_in() -> ConnectGoogleResult:
        handlers = await get_handlers()
        return await handlers.create(ConnectGoogleHandler).handle(
            ConnectGoogleCommand(open_browser=open_browser, port=args.port)
        )

    try:
        result = run_async(sign_in)
    except GoogleApiDisabledError as error:
        raise CliError(
            "Google won't let Lykke read calendars. Check that the Google Calendar API is\n"
            f"turned on, then run `make google-connect`:\n{_CALENDAR_API_URL}"
        ) from error
    except GoogleConnectionError as error:
        raise CliError(f"{error.message}. Nothing was changed.") from error

    print(f"{'Reconnected' if result.reconnected else 'Connected'} {result.account}.\n")
    for calendar in result.calendars:
        print(f"  {'on ' if calendar.sync_enabled else 'off'}  {calendar.name}")
    print(
        "\nCalendars that are on appear in Lykke within a minute or so while it's running."
    )
    print("Choose others in the app, under Settings, Calendars.")


def _describe_sync(calendar: CalendarEntity) -> str:
    if not calendar.sync_enabled:
        return "off"
    if calendar.sync_error == CalendarSyncError.RECONNECT:
        return "needs `make google-connect`"
    if calendar.sync_error:
        return "last sync failed, will try again"
    if calendar.last_sync_at:
        return f"synced {time_ago(calendar.last_sync_at)}"
    return "waiting for the first sync"


def show_status(_args: argparse.Namespace) -> None:
    """Show which accounts are connected and how syncing is going."""
    accounts = run_async(_get_status).accounts
    if not accounts:
        print("Google isn't connected. Run `make google-setup` to start.")
        return
    for account in accounts:
        print(account.name)
        for calendar in account.calendars:
            print(f"  {calendar.name}: {_describe_sync(calendar)}")


def _pick_account(accounts: list[GoogleAccount], wanted: str | None) -> GoogleAccount:
    if wanted:
        accounts = [account for account in accounts if account.name == wanted]
    if not accounts:
        raise CliError(f"{'That account' if wanted else 'Google'} isn't connected.")
    if len(accounts) == 1:
        return accounts[0]
    choice = choose([account.name for account in accounts], "Which account? Number")
    if choice is None:
        raise CliError("Nothing was changed.")
    return accounts[choice]


def disconnect(args: argparse.Namespace) -> None:
    """Forget a Google account."""
    account = _pick_account(run_async(_get_status).accounts, args.account)
    if not args.yes and not confirm(f"Disconnect {account.name}?"):
        raise CliError("Nothing was changed.")
    delete = args.delete_events or (
        not args.yes and confirm("Also remove its calendars and events from Lykke?")
    )

    async def forget() -> bool:
        handlers = await get_handlers()
        return await handlers.create(DisconnectGoogleHandler).handle(
            DisconnectGoogleCommand(
                auth_token_id=account.auth_token_id, delete_calendars=delete
            )
        )

    revoked = run_async(forget)
    print(f"Disconnected {account.name}.")
    if not revoked:
        print("Google didn't confirm it. To be sure, remove Lykke's access yourself at")
        print("https://myaccount.google.com/connections")

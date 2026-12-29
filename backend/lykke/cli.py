"""The `lykke` command: things that may only be done on the machine itself.

Commands talk to the database directly, so none of this is reachable over the API.
"""

from __future__ import annotations

import argparse
import asyncio
import os
import shlex
import sys
import warnings
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

from loguru import logger
from sqlalchemy import inspect
from sqlalchemy.exc import OperationalError

from lykke.core.config import settings
from lykke.domain.value_objects import CalendarSyncError
from lykke.infrastructure import auth
from lykke.infrastructure.database.utils import close_engine, get_engine

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Sequence

    from lykke.domain.entities import CalendarEntity
    from lykke.presentation.handler_factory import CommandHandlerFactory

_BACKEND_DIR = Path(__file__).resolve().parent.parent


class CliError(Exception):
    """Something the person running the command needs to know or fix."""


def _ask(question: str, default: str | None = None) -> str:
    suffix = f" [{default}]" if default else ""
    try:
        answer = input(f"{question}{suffix}: ").strip()
    except EOFError:
        answer = ""
    return answer or default or ""


def _confirm(question: str) -> bool:
    return _ask(f"{question} (y/N)").lower() in {"y", "yes"}


def _print_password(password: str) -> None:
    print(f"\n  Password: {password}\n")
    print("Sign in with it on each of your devices. It won't be shown again;")
    print("`lykke reset-password` makes a new one.")


def _run_migrations() -> None:
    from alembic import command
    from alembic.config import Config

    config = Config()  # without alembic.ini, so it doesn't log every step
    config.set_main_option("script_location", str(_BACKEND_DIR / "alembic"))
    command.upgrade(config, "head")


async def _has_existing_users() -> bool:
    from lykke.infrastructure.database.tables import users_tbl

    async with get_engine().connect() as conn:
        if not await conn.run_sync(lambda c: inspect(c).has_table("users")):
            return False
        result = await conn.execute(users_tbl.select().with_only_columns(users_tbl.c.id))
        return result.first() is not None


async def _is_set_up() -> bool:
    async with get_engine().connect() as conn:
        if not await conn.run_sync(lambda c: inspect(c).has_table("device_sessions")):
            return False
    return any(candidate.is_owner for candidate in await auth.list_owner_candidates())


def _pick_candidate(
    candidates: list[auth.OwnerCandidate], wanted: str | None
) -> auth.OwnerCandidate | None:
    """Decide which existing user becomes the owner. None means a new one."""
    if wanted is not None:
        for candidate in candidates:
            if str(candidate.id) == wanted:
                return candidate
        raise CliError(f"There is no user with ID {wanted}")
    if len(candidates) <= 1:
        return candidates[0] if candidates else None

    print("This database holds more than one user. Whose data should Lykke use?\n")
    for number, candidate in enumerate(candidates, start=1):
        created = f"{candidate.created_at:%Y-%m-%d}"
        print(f"  {number}. {candidate.name or 'No name'}, since {created}  {candidate.id}")
    answer = _ask("\nNumber")
    if not answer.isdigit() or not 1 <= int(answer) <= len(candidates):
        raise CliError("Nothing was changed. Run `lykke setup` again to choose.")
    return candidates[int(answer) - 1]


def _setup(args: argparse.Namespace) -> None:
    if _run(_is_set_up):
        raise CliError(
            "Lykke is already set up. Use `lykke reset-password` for a new password."
        )
    if _run(_has_existing_users) and not args.yes:
        print("This database already has data. Setting up updates it to this version,")
        print("which removes emails and old passwords and can't be undone.")
        if not _confirm("Do you have a backup, and want to continue?"):
            raise CliError("Nothing was changed.")

    print("Preparing the database...")
    _run_migrations()

    async def finish() -> str:
        candidate = _pick_candidate(await auth.list_owner_candidates(), args.user)
        current_name = candidate.name if candidate else None
        name = args.name or _ask("What should Lykke call you?", current_name)
        return await auth.set_up_owner(
            name=name or None, adopt_user_id=candidate.id if candidate else None
        )

    password = _run(finish)
    print(f"\nLykke is ready at {settings.WEB_DOMAIN}")
    _print_password(password)


def _require_set_up() -> None:
    if not _run(_is_set_up):
        raise CliError("Lykke isn't set up yet. Run `lykke setup` first.")


def _reset_password(args: argparse.Namespace) -> None:
    _require_set_up()
    if not args.yes and not _confirm("This signs out all of your devices. Continue?"):
        raise CliError("Nothing was changed.")
    password = _run(auth.reset_owner_password)
    print("Done. Every device has been signed out.")
    _print_password(password)


def _ago(moment: datetime) -> str:
    seconds = int((datetime.now(UTC) - moment).total_seconds())
    for size, unit in ((86400, "day"), (3600, "hour"), (60, "minute")):
        if seconds >= size:
            count = seconds // size
            return f"{count} {unit}{'' if count == 1 else 's'} ago"
    return "just now"


def _devices(_args: argparse.Namespace) -> None:
    _require_set_up()
    devices = _run(auth.list_devices)
    if not devices:
        print("No devices are signed in.")
        return
    for device in devices:
        added = f"{device.created_at:%Y-%m-%d}"
        print(
            f"{device.id.hex[:8]}  {device.name:<20} "
            f"added {added}, last seen {_ago(device.last_seen_at)}"
        )
    print("\nSign one out with `lykke devices remove <id>`.")


def _devices_remove(args: argparse.Namespace) -> None:
    _require_set_up()

    async def remove() -> auth.Device:
        prefix = args.id.replace("-", "").lower()
        matches = [d for d in await auth.list_devices() if d.id.hex.startswith(prefix)]
        if len(matches) != 1:
            problem = "No device has" if not matches else "More than one device has"
            raise CliError(f"{problem} an ID starting with {args.id}")
        await auth.remove_device(matches[0].id)
        return matches[0]

    print(f"Signed out {_run(remove).name}.")


_GOOGLE_SETUP_STEPS = (
    (
        "Create a project. Any name will do, such as Lykke.",
        "https://console.cloud.google.com/projectcreate",
    ),
    (
        "Turn on the Google Calendar API. Check that your new project is selected at the\n"
        "   top, then choose Enable.",
        "https://console.cloud.google.com/apis/library/calendar-json.googleapis.com",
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


async def _google_handlers() -> CommandHandlerFactory:
    from lykke.infrastructure.gateways import StubPubSubGateway
    from lykke.infrastructure.repository_factories import (
        SqlAlchemyReadOnlyRepositoryFactory,
    )
    from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
    from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
    from lykke.presentation.handler_factory import CommandHandlerFactory

    [owner] = await UnauthenticatedIdentityAccess().list_all_users()
    return CommandHandlerFactory(
        user=owner,
        ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
        # Sign-ins are secret, so changes made here aren't announced to anything.
        uow_factory=SqlAlchemyUnitOfWorkFactory(pubsub_gateway=StubPubSubGateway()),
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
        try:
            answer = "".join(shlex.split(answer)[:1]) or answer
        except ValueError:
            pass
    return Path(answer).expanduser()


def _google_setup(args: argparse.Namespace) -> None:
    from lykke.infrastructure import google_sign_in

    _require_set_up()
    if args.file is None:
        print("Lykke reads your calendar with a Google client that belongs to you, so no one")
        print("else is involved. Making one is free and takes about ten minutes, once.")
        for number, (step, url) in enumerate(_GOOGLE_SETUP_STEPS, start=1):
            print(f"\n{number}. {step}\n   {url}")
            _ask("   Press Enter when that's done")
        answer = _ask("\nWhere is the downloaded file?", _find_downloaded_client())
        if not answer:
            raise CliError("Nothing was changed. Run `lykke google setup` to continue.")
        file = _parse_dropped_path(answer)
    else:
        file = Path(args.file).expanduser()

    try:
        google_sign_in.save_client_file(file)
    except google_sign_in.ClientFileError as error:
        raise CliError(f"{error}.") from error
    print("Saved. You can delete the downloaded file.\n")
    _google_connect(args)


def _google_connect(args: argparse.Namespace) -> None:
    from google.auth.exceptions import GoogleAuthError
    from googleapiclient.errors import HttpError
    from oauthlib.oauth2 import OAuth2Error  # type: ignore[import-untyped]

    from lykke.application.commands.google import (
        ConnectGoogleCommand,
        ConnectGoogleHandler,
        ConnectGoogleResult,
    )
    from lykke.infrastructure import google_sign_in

    _require_set_up()
    if not google_sign_in.CLIENT_FILE.exists():
        raise CliError("Lykke needs a Google client first. Run `lykke google setup`.")

    # Over SSH, a browser would open on the wrong computer, if at all.
    open_browser = not args.no_browser and "SSH_CONNECTION" not in os.environ
    print("Google will warn that it hasn't verified this app. That's expected, because the")
    print('app is your own: choose Advanced, then "Go to Lykke (unsafe)".\n')
    if not open_browser:
        print("If your browser is on another computer, first run this there, and keep it open:")
        print(f"\n  ssh -L {args.port}:127.0.0.1:{args.port} <this machine>\n")

    async def connect() -> ConnectGoogleResult:
        handlers = await _google_handlers()
        token = await asyncio.to_thread(
            google_sign_in.sign_in,
            handlers.user.id,
            open_browser=open_browser,
            port=args.port,
        )
        return await handlers.create(ConnectGoogleHandler).handle(
            ConnectGoogleCommand(token=token)
        )

    try:
        result = _run(connect)
    except OAuth2Error as error:
        raise CliError(
            f"Google didn't give access ({error.error}). Nothing was changed."
        ) from error
    except HttpError as error:
        if error.resp.status != 403:
            raise CliError(f"Google answered with an error: {error.reason}") from error
        raise CliError(
            "Google won't let Lykke read calendars. Check that the Google Calendar API is\n"
            f"turned on, then run `lykke google connect`:\n{_GOOGLE_SETUP_STEPS[1][1]}"
        ) from error
    except (GoogleAuthError, OSError) as error:
        raise CliError(f"Couldn't connect to Google: {error}") from error

    print(f"{'Reconnected' if result.reconnected else 'Connected'} {result.account}.\n")
    for calendar in result.calendars:
        print(f"  {'on ' if calendar.sync_enabled else 'off'}  {calendar.name}")
    print("\nCalendars that are on appear in Lykke within a minute or so while it's running.")
    print("Choose others in the app, under Settings, Calendars.")


@dataclass(frozen=True)
class _GoogleAccount:
    token_id: UUID
    name: str
    calendars: list[CalendarEntity]


async def _google_accounts() -> list[_GoogleAccount]:
    handlers = await _google_handlers()
    repos = handlers.ro_repo_factory.create(handlers.user)
    calendars = await repos.calendar_ro_repo.all()
    accounts = []
    for token in await repos.auth_token_ro_repo.all():
        if token.platform != "google":
            continue
        own = [c for c in calendars if c.auth_token_id == token.id]
        # A primary calendar is named after its account; the rest are at google.com.
        names = [c.platform_id for c in own if not c.platform_id.endswith("google.com")]
        name = names[0] if names else "Google account"
        accounts.append(_GoogleAccount(token.id, name, own))
    return accounts


def _google_status(_args: argparse.Namespace) -> None:
    _require_set_up()
    accounts = _run(_google_accounts)
    if not accounts:
        print("Google isn't connected. Run `lykke google setup` to start.")
        return
    for account in accounts:
        print(account.name)
        for calendar in account.calendars:
            if not calendar.sync_enabled:
                state = "off"
            elif calendar.sync_error == CalendarSyncError.RECONNECT:
                state = "needs `lykke google connect`"
            elif calendar.sync_error:
                state = "last sync failed, will try again"
            elif calendar.last_sync_at:
                state = f"synced {_ago(calendar.last_sync_at)}"
            else:
                state = "waiting for the first sync"
            print(f"  {calendar.name}: {state}")


def _google_disconnect(args: argparse.Namespace) -> None:
    from lykke.application.commands.google import (
        DisconnectGoogleCommand,
        DisconnectGoogleHandler,
    )

    _require_set_up()
    accounts = _run(_google_accounts)
    if args.account:
        accounts = [account for account in accounts if account.name == args.account]
    if not accounts:
        what = "That account" if args.account else "Google"
        raise CliError(f"{what} isn't connected.")
    account = accounts[0]
    if len(accounts) > 1:
        for number, option in enumerate(accounts, start=1):
            print(f"  {number}. {option.name}")
        answer = _ask("\nWhich account? Number")
        if not answer.isdigit() or not 1 <= int(answer) <= len(accounts):
            raise CliError("Nothing was changed.")
        account = accounts[int(answer) - 1]

    if not args.yes and not _confirm(f"Disconnect {account.name}?"):
        raise CliError("Nothing was changed.")
    delete = args.delete_events or (
        not args.yes and _confirm("Also remove its calendars and events from Lykke?")
    )

    async def disconnect() -> bool:
        handlers = await _google_handlers()
        return await handlers.create(DisconnectGoogleHandler).handle(
            DisconnectGoogleCommand(
                auth_token_id=account.token_id, delete_calendars=delete
            )
        )

    revoked = _run(disconnect)
    print(f"Disconnected {account.name}.")
    if not revoked:
        print("Google didn't confirm it. To be sure, remove Lykke's access yourself at")
        print("https://myaccount.google.com/connections")


def _run[T](function: Callable[[], Awaitable[T]]) -> T:
    """Run one async step on its own event loop, with its own database connections."""

    async def main() -> T:
        try:
            return await function()
        finally:
            await close_engine()

    return asyncio.run(main())


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="lykke", description=__doc__.splitlines()[0])
    commands = parser.add_subparsers(dest="command", required=True)

    setup = commands.add_parser("setup", help="prepare the database and get a password")
    setup.add_argument("--name", help="what Lykke should call you")
    setup.add_argument("--user", type=lambda v: str(UUID(v)), help="existing user to keep")
    setup.add_argument("--yes", action="store_true", help="don't ask about backups")
    setup.set_defaults(run=_setup)

    reset = commands.add_parser(
        "reset-password", help="make a new password and sign out every device"
    )
    reset.add_argument("--yes", action="store_true", help="don't ask first")
    reset.set_defaults(run=_reset_password)

    devices = commands.add_parser("devices", help="list or sign out devices")
    devices.set_defaults(run=_devices)
    device_commands = devices.add_subparsers(dest="device_command")
    remove = device_commands.add_parser("remove", help="sign one device out")
    remove.add_argument("id", help="the ID shown by `lykke devices`")
    remove.set_defaults(run=_devices_remove)

    google = commands.add_parser("google", help="connect Google Calendar")
    google.set_defaults(run=_google_status)
    google_commands = google.add_subparsers(dest="google_command")

    google_setup = google_commands.add_parser("setup", help="start here: a step by step guide")
    google_setup.add_argument("--file", help="skip the guide and use this client file")
    google_setup.set_defaults(run=_google_setup)
    connect = google_commands.add_parser("connect", help="sign in, or sign in again")
    connect.set_defaults(run=_google_connect)
    for command in (google_setup, connect):
        command.add_argument(
            "--no-browser", action="store_true", help="show the address instead of opening it"
        )
        command.add_argument(
            "--port", type=int, default=8765, help="local port for Google's answer"
        )

    disconnect = google_commands.add_parser("disconnect", help="forget a Google account")
    disconnect.add_argument("account", nargs="?", help="its email address")
    disconnect.add_argument("--yes", action="store_true", help="don't ask first")
    disconnect.add_argument(
        "--delete-events", action="store_true", help="also remove its calendars and events"
    )
    disconnect.set_defaults(run=_google_disconnect)

    return parser


def main(argv: Sequence[str] | None = None) -> int:
    logger.remove()
    args = _build_parser().parse_args(argv)
    try:
        args.run(args)
    except CliError as error:
        print(error, file=sys.stderr)
        return 1
    except OperationalError as error:
        reason = str(error.orig).splitlines()[0]
        print(f"Can't reach the database: {reason}", file=sys.stderr)
        print("Is it running? Try `docker compose up -d postgres`.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    # Libraries warn about each other here; none of it is for the person at the terminal.
    warnings.simplefilter("ignore")
    sys.exit(main())

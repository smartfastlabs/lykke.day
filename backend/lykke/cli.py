"""The `lykke` command: things that may only be done on the machine itself.

Commands talk to the database directly, so none of this is reachable over the API.
"""

from __future__ import annotations

import argparse
import asyncio
import sys
from datetime import UTC, datetime
from pathlib import Path
from typing import TYPE_CHECKING
from uuid import UUID

from loguru import logger
from sqlalchemy import inspect
from sqlalchemy.exc import OperationalError

from lykke.core.config import settings
from lykke.infrastructure import auth
from lykke.infrastructure.database.utils import close_engine, get_engine

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Sequence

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
    sys.exit(main())

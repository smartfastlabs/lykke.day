"""Manage Lykke from the machine it runs on."""

from __future__ import annotations

import argparse
import sys
from typing import TYPE_CHECKING
from uuid import UUID

from loguru import logger
from sqlalchemy.exc import OperationalError

from lykke.presentation.cli import google, owner
from lykke.presentation.cli.terminal import CliError

if TYPE_CHECKING:
    from collections.abc import Sequence


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="python -m lykke.presentation.cli", description=__doc__
    )
    commands = parser.add_subparsers(dest="command", required=True)

    setup = commands.add_parser("setup", help="prepare the database and get a password")
    setup.add_argument("--name", help="what Lykke should call you")
    setup.add_argument("--user", type=UUID, help="existing user to keep")
    setup.add_argument("--yes", action="store_true", help="don't ask about backups")
    setup.set_defaults(run=owner.set_up)

    reset = commands.add_parser(
        "reset-password", help="make a new password and sign out every device"
    )
    reset.add_argument("--yes", action="store_true", help="don't ask first")
    reset.set_defaults(run=owner.reset_password)

    devices = commands.add_parser("devices", help="list or sign out devices")
    devices.set_defaults(run=owner.list_devices)
    device_commands = devices.add_subparsers(dest="device_command")
    remove = device_commands.add_parser("remove", help="sign one device out")
    remove.add_argument("id", help="the ID shown by `make devices`")
    remove.set_defaults(run=owner.remove_device)

    google_parser = commands.add_parser("google", help="connect Google Calendar")
    google_parser.set_defaults(run=google.show_status)
    google_commands = google_parser.add_subparsers(dest="google_command")

    google_setup = google_commands.add_parser(
        "setup", help="start here: a step by step guide"
    )
    google_setup.add_argument("--file", help="skip the guide and use this client file")
    google_setup.set_defaults(run=google.set_up)
    connect = google_commands.add_parser("connect", help="sign in, or sign in again")
    connect.set_defaults(run=google.connect)
    for command in (google_setup, connect):
        command.add_argument(
            "--no-browser",
            action="store_true",
            help="show the address instead of opening it",
        )
        command.add_argument(
            "--port", type=int, default=8765, help="local port for Google's answer"
        )

    disconnect = google_commands.add_parser(
        "disconnect", help="forget a Google account"
    )
    disconnect.add_argument("account", nargs="?", help="its email address")
    disconnect.add_argument("--yes", action="store_true", help="don't ask first")
    disconnect.add_argument(
        "--delete-events",
        action="store_true",
        help="also remove its calendars and events",
    )
    disconnect.set_defaults(run=google.disconnect)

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
        print("Is it running? Try `make docker-up`.", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("\nStopped.", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())

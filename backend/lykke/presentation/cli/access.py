"""Setting Lykke up, the password, and signed-in devices."""

import argparse

from lykke.application.commands.auth import (
    RemoveDeviceCommand,
    RemoveDeviceHandler,
    ResetPasswordCommand,
    ResetPasswordHandler,
    SetUpCommand,
    SetUpHandler,
)
from lykke.application.queries.auth import ListDevicesHandler, ListDevicesQuery
from lykke.core.config import app_config
from lykke.domain.entities import DeviceSessionEntity

from .terminal import CliError, ask, confirm, time_ago
from .wiring import get_handlers, get_setup_handlers, is_set_up, run_async


def _print_password(password: str) -> None:
    print(f"\n  Password: {password}\n")
    print("Sign in with it on each of your devices. It won't be shown again;")
    print("`make reset-password` makes a new one.")


def set_up(args: argparse.Namespace) -> None:
    """Choose a name and get a password."""

    async def create() -> str:
        if is_set_up():
            raise CliError(
                "Lykke is already set up. Use `make reset-password` for a new password."
            )
        handlers = get_setup_handlers()
        name = args.name or ask(
            "What should Lykke call you?", handlers.user_settings.name
        )
        return await handlers.create(SetUpHandler).handle(
            SetUpCommand(name=name or None)
        )

    password = run_async(create)
    print(f"\nLykke is ready at {app_config.WEB_DOMAIN}")
    _print_password(password)


def reset_password(args: argparse.Namespace) -> None:
    """Replace the password."""

    async def reset() -> str:
        handlers = get_handlers()
        if not args.yes and not confirm(
            "This signs out all of your devices. Continue?"
        ):
            raise CliError("Nothing was changed.")
        return await handlers.create(ResetPasswordHandler).handle(
            ResetPasswordCommand()
        )

    password = run_async(reset)
    print("Done. Every device has been signed out.")
    _print_password(password)


def list_devices(_args: argparse.Namespace) -> None:
    """Show which devices are signed in."""

    async def load() -> list[DeviceSessionEntity]:
        handlers = get_handlers()
        return await handlers.query_factory.create(ListDevicesHandler).handle(
            ListDevicesQuery()
        )

    devices = run_async(load)
    if not devices:
        print("No devices are signed in.")
        return
    for device in devices:
        print(
            f"{device.id.hex[:8]}  {device.name:<20} "
            f"added {device.created_at:%Y-%m-%d}, "
            f"last seen {time_ago(device.last_seen_at)}"
        )
    print("\nSign one out with `make device-remove ID=<id>`.")


def remove_device(args: argparse.Namespace) -> None:
    """Sign one device out."""

    async def remove() -> str:
        handlers = get_handlers()
        devices = await handlers.query_factory.create(ListDevicesHandler).handle(
            ListDevicesQuery()
        )
        prefix = args.id.replace("-", "").lower()
        matches = [device for device in devices if device.id.hex.startswith(prefix)]
        if len(matches) != 1:
            problem = "No device has" if not matches else "More than one device has"
            raise CliError(f"{problem} an ID starting with {args.id}")
        await handlers.create(RemoveDeviceHandler).handle(
            RemoveDeviceCommand(device_session_id=matches[0].id)
        )
        return matches[0].name

    print(f"Signed out {run_async(remove)}.")

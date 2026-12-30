"""Setting Lykke up, signing in, and signed-in devices."""

import argparse

from lykke.application.commands.auth import (
    CreateLoginCodeCommand,
    CreateLoginCodeHandler,
    RemoveAllDevicesCommand,
    RemoveAllDevicesHandler,
    RemoveDeviceCommand,
    RemoveDeviceHandler,
    SetUpCommand,
    SetUpHandler,
)
from lykke.application.queries.auth import ListDevicesHandler, ListDevicesQuery
from lykke.core.config import app_config
from lykke.domain.entities import DeviceSessionEntity
from lykke.presentation.login_link import get_login_link, make_qr_code

from .terminal import CliError, ask, confirm, print_qr_code, time_ago
from .wiring import get_handlers, get_setup_handlers, run_async


def set_up(args: argparse.Namespace) -> None:
    """Choose a name and get a code for the first device."""

    async def create() -> None:
        handlers = get_setup_handlers()
        name = args.name or ask(
            "What should Lykke call you?", handlers.user_settings.name
        )
        await handlers.create(SetUpHandler).handle(SetUpCommand(name=name or None))

    run_async(create)
    print("\nLykke is ready. Start it with `make serve` and `make serve-frontend`.\n")
    log_in(args)


def log_in(_args: argparse.Namespace) -> None:
    """Show a code that signs a device in."""

    async def create() -> str:
        created = (
            await get_handlers()
            .create(CreateLoginCodeHandler)
            .handle(CreateLoginCodeCommand())
        )
        return created.code

    code = run_async(create)
    link = get_login_link(code)
    if link is not None:
        print("Scan this with your phone's camera:\n")
        print_qr_code(make_qr_code(link))
        print(f"\nOr open {app_config.WEB_DOMAIN} and type this code:")
    else:
        print(f"Open {app_config.WEB_DOMAIN} and type this code:")
    print(f"\n  {code}\n")
    print("It works once, for 10 minutes. `make login` makes a new one.")
    if link is None:
        print("Only this computer can open that address. For others, see the README.")


def remove_all_devices(args: argparse.Namespace) -> None:
    """Sign every device out."""

    async def remove() -> None:
        handlers = get_handlers()
        if not args.yes and not confirm(
            "This signs out all of your devices. Continue?"
        ):
            raise CliError("Nothing was changed.")
        await handlers.create(RemoveAllDevicesHandler).handle(RemoveAllDevicesCommand())

    run_async(remove)
    print("Every device has been signed out. `make login` signs one in.")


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

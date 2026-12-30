"""Setting Lykke up, the password, and signed-in devices."""

import argparse
from uuid import UUID

from lykke.application.commands.auth import (
    RemoveDeviceCommand,
    RemoveDeviceHandler,
    ResetPasswordCommand,
    ResetPasswordHandler,
    SetUpOwnerCommand,
)
from lykke.application.queries.auth import ListDevicesHandler, ListDevicesQuery
from lykke.core.config import settings
from lykke.domain.entities import DeviceSessionEntity, UserEntity
from lykke.infrastructure.database.migrations import has_users, migrate_to
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess

from .terminal import CliError, ask, choose, confirm, time_ago
from .wiring import find_owner, get_handlers, get_set_up_owner_handler, run_async


def _print_password(password: str) -> None:
    print(f"\n  Password: {password}\n")
    print("Sign in with it on each of your devices. It won't be shown again;")
    print("`make reset-password` makes a new one.")


def _pick_existing_user(
    users: list[UserEntity], wanted: UUID | None
) -> UserEntity | None:
    """Decide which existing user becomes the owner. None means a new one."""
    if wanted is not None:
        for user in users:
            if user.id == wanted:
                return user
        raise CliError(f"There is no user with ID {wanted}")
    if len(users) <= 1:
        return users[0] if users else None

    print("This database holds more than one user. Whose data should Lykke use?\n")
    choice = choose(
        [
            f"{user.name or 'No name'}, since {user.created_at:%Y-%m-%d}  {user.id}"
            for user in users
        ],
        "Number",
    )
    if choice is None:
        raise CliError("Nothing was changed. Run `make setup` again to choose.")
    return users[choice]


def set_up(args: argparse.Namespace) -> None:
    """Prepare the database and create the owner."""
    if run_async(find_owner):
        raise CliError(
            "Lykke is already set up. Use `make reset-password` for a new password."
        )
    if run_async(has_users) and not args.yes:
        print("This database already has data. Setting up updates it to this version,")
        print("which removes emails and old passwords and can't be undone.")
        if not confirm("Do you have a backup, and want to continue?"):
            raise CliError("Nothing was changed.")

    print("Preparing the database...")
    migrate_to("head")

    async def finish() -> str:
        users = await UnauthenticatedIdentityAccess().list_all_users()
        existing = _pick_existing_user(users, args.user)
        current_name = existing.name if existing else None
        name = args.name or ask("What should Lykke call you?", current_name)
        return await get_set_up_owner_handler().handle(
            SetUpOwnerCommand(
                name=name or None, existing_user_id=existing.id if existing else None
            )
        )

    password = run_async(finish)
    print(f"\nLykke is ready at {settings.WEB_DOMAIN}")
    _print_password(password)


def reset_password(args: argparse.Namespace) -> None:
    """Replace the password."""

    async def reset() -> str:
        handlers = await get_handlers()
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
        handlers = await get_handlers()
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
        handlers = await get_handlers()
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

"""Calendar-related background worker tasks."""

from datetime import timedelta
from typing import Annotated, Protocol
from uuid import UUID

from loguru import logger
from taskiq_dependencies import Depends

from lykke.application.commands.calendar import SyncAllCalendarsCommand
from lykke.application.gateways.google_protocol import GoogleCalendarGatewayProtocol
from lykke.application.identity import UnauthenticatedIdentityAccessProtocol
from lykke.application.unit_of_work import ReadOnlyRepositoryFactory, UnitOfWorkFactory
from lykke.core.constants import CALENDAR_STALE_AFTER
from lykke.infrastructure.calendar_sync_lock import calendar_sync_lock
from lykke.infrastructure.gateways import RedisPubSubGateway
from lykke.infrastructure.workers.config import broker

from .common import (
    get_google_gateway,
    get_identity_access,
    get_read_only_repository_factory,
    get_sync_all_calendars_handler,
    get_unit_of_work_factory,
    load_user,
)


class _SyncAllCalendarsHandler(Protocol):
    async def handle(self, command: SyncAllCalendarsCommand) -> object: ...


@broker.task(schedule=[{"cron": "* * * * *"}])  # type: ignore[untyped-decorator]
async def poll_calendars_task(
    identity_access: Annotated[
        UnauthenticatedIdentityAccessProtocol, Depends(get_identity_access)
    ],
) -> None:
    """Sync whichever calendars are due.

    Each calendar knows when its turn is, so this catches up by itself after the machine
    was asleep or off.
    """
    for user in await identity_access.list_all_users():
        await sync_calendars_task(user_id=user.id)


@broker.task  # type: ignore[untyped-decorator]
async def sync_calendars_task(
    user_id: UUID,
    only_if_stale: bool = False,
    *,
    handler: _SyncAllCalendarsHandler | None = None,
    uow_factory: UnitOfWorkFactory | None = None,
    ro_repo_factory: ReadOnlyRepositoryFactory | None = None,
    google_gateway: GoogleCalendarGatewayProtocol | None = None,
    pubsub_gateway: RedisPubSubGateway | None = None,
) -> None:
    """Sync a user's calendars in the background.

    Args:
        user_id: The user whose calendars to sync.
        only_if_stale: Also sync calendars that aren't due yet but were last checked more
            than a moment ago, for when the app is opened.
    """
    async with calendar_sync_lock(user_id) as acquired:
        if not acquired:
            logger.info("Calendars are already syncing")
            return

        pubsub_gateway = pubsub_gateway or RedisPubSubGateway()
        try:
            if handler is None:
                handler = get_sync_all_calendars_handler(
                    user=await load_user(user_id),
                    uow_factory=uow_factory or get_unit_of_work_factory(pubsub_gateway),
                    ro_repo_factory=ro_repo_factory
                    or get_read_only_repository_factory(),
                    google_gateway=google_gateway or get_google_gateway(),
                )
            max_age: timedelta | None = CALENDAR_STALE_AFTER if only_if_stale else None
            await handler.handle(SyncAllCalendarsCommand(max_age=max_age))
        finally:
            await pubsub_gateway.close()

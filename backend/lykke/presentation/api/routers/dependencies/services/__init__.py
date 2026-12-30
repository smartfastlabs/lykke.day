"""What routes need from the running app. Works for HTTP and WebSocket routes."""

from dataclasses import dataclass
from typing import Annotated, cast

from fastapi import Depends
from starlette.requests import HTTPConnection

from lykke.application.background import BackgroundProtocol
from lykke.application.gateways.pubsub_protocol import PubSubGatewayProtocol
from lykke.application.queries import (
    GetDayBrainDumpsHandler,
    GetDayCalendarEntriesHandler,
    GetDayEntityHandler,
    GetDayMessagesHandler,
    GetDayPushNotificationsHandler,
    GetDayRoutinesHandler,
    GetDayTasksHandler,
)
from lykke.application.unit_of_work import (
    ReadOnlyRepositoryFactory,
    UnitOfWorkFactory,
)
from lykke.domain.value_objects import Settings
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import QueryHandlerFactory


def get_pubsub_gateway(connection: HTTPConnection) -> PubSubGatewayProtocol:
    """Get the live updates that everything in this process shares."""
    return cast("PubSubGatewayProtocol", connection.app.state.pubsub_gateway)


def get_background(connection: HTTPConnection) -> BackgroundProtocol:
    """Get what runs commands in the background."""
    return cast("BackgroundProtocol", connection.app.state.background)


def get_read_only_repository_factory() -> ReadOnlyRepositoryFactory:
    """Get a ReadOnlyRepositoryFactory instance."""
    return SqlAlchemyReadOnlyRepositoryFactory()


async def get_current_settings(
    ro_repo_factory: Annotated[
        ReadOnlyRepositoryFactory, Depends(get_read_only_repository_factory)
    ],
) -> Settings:
    """Get the settings as they are at the start of the request."""
    return await ro_repo_factory.create().settings_ro_repo.get()


def get_unit_of_work_factory(
    pubsub_gateway: Annotated[PubSubGatewayProtocol, Depends(get_pubsub_gateway)],
    background: Annotated[BackgroundProtocol, Depends(get_background)],
) -> UnitOfWorkFactory:
    """Get a UnitOfWorkFactory instance."""
    return SqlAlchemyUnitOfWorkFactory(
        pubsub_gateway=pubsub_gateway, background=background
    )


@dataclass(frozen=True)
class DayContextPartHandlers:
    """Container for DayContext part query handlers."""

    day: GetDayEntityHandler
    tasks: GetDayTasksHandler
    calendar_entries: GetDayCalendarEntriesHandler
    routines: GetDayRoutinesHandler
    brain_dumps: GetDayBrainDumpsHandler
    push_notifications: GetDayPushNotificationsHandler
    messages: GetDayMessagesHandler


def get_day_context_part_handlers(
    settings: Annotated[Settings, Depends(get_current_settings)],
    ro_repo_factory: Annotated[
        ReadOnlyRepositoryFactory, Depends(get_read_only_repository_factory)
    ],
) -> DayContextPartHandlers:
    """Get the handlers that load a day in parts."""
    factory = QueryHandlerFactory(settings=settings, ro_repo_factory=ro_repo_factory)
    return DayContextPartHandlers(
        day=factory.create(GetDayEntityHandler),
        tasks=factory.create(GetDayTasksHandler),
        calendar_entries=factory.create(GetDayCalendarEntriesHandler),
        routines=factory.create(GetDayRoutinesHandler),
        brain_dumps=factory.create(GetDayBrainDumpsHandler),
        push_notifications=factory.create(GetDayPushNotificationsHandler),
        messages=factory.create(GetDayMessagesHandler),
    )

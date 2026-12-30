"""Handlers for the command line, outside of any API request or worker."""

import asyncio
from collections.abc import Awaitable, Callable

from lykke.application.commands.auth import SetUpOwnerHandler
from lykke.application.unit_of_work import UnitOfWorkFactory
from lykke.domain.entities import UserEntity
from lykke.infrastructure.database.migrations import has_table
from lykke.infrastructure.database.utils import close_engine
from lykke.infrastructure.gateways import StubPubSubGateway
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory

from .terminal import CliError


def run_async[T](function: Callable[[], Awaitable[T]]) -> T:
    """Run one async step on its own event loop, with its own database connections."""

    async def main() -> T:
        try:
            return await function()
        finally:
            await close_engine()

    return asyncio.run(main())


def _get_unit_of_work_factory() -> UnitOfWorkFactory:
    # Redis can't be reached from outside Docker, so open apps aren't told about changes.
    return SqlAlchemyUnitOfWorkFactory(pubsub_gateway=StubPubSubGateway())


async def find_owner() -> UserEntity | None:
    """Get the owner, or None if Lykke isn't set up (or still has the hosted schema)."""
    if not await has_table("device_sessions"):
        return None
    owners = await UnauthenticatedIdentityAccess().list_active_users()
    return owners[0] if owners else None


async def get_handlers() -> CommandHandlerFactory:
    """Get the owner's handlers. Query handlers come from its query_factory."""
    owner = await find_owner()
    if owner is None:
        raise CliError("Lykke isn't set up yet. Run `make setup` first.")
    return CommandHandlerFactory(
        user=owner,
        ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
        uow_factory=_get_unit_of_work_factory(),
    )


def get_set_up_owner_handler() -> SetUpOwnerHandler:
    """Get the handler that creates the owner."""
    return SetUpOwnerHandler(
        identity_access=UnauthenticatedIdentityAccess(),
        uow_factory=_get_unit_of_work_factory(),
    )

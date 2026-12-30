"""Handlers for the command line, outside of the running app."""

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

from lykke.application.commands.auth import SetUpOwnerHandler
from lykke.application.unit_of_work import UnitOfWorkFactory
from lykke.domain.entities import UserEntity
from lykke.infrastructure.gateways import InMemoryPubSubGateway
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory

from .terminal import CliError


def run_async[T](function: Callable[[], Coroutine[Any, Any, T]]) -> T:
    """Run one async step on its own event loop."""
    return asyncio.run(function())


def _get_unit_of_work_factory() -> UnitOfWorkFactory:
    # Open apps listen to another process, so they see changes when they next load.
    return SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway())


async def find_owner() -> UserEntity | None:
    """Get the owner, or None if Lykke isn't set up."""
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

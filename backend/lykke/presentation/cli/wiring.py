"""Handlers for the command line, outside of the running app."""

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

from lykke.infrastructure.gateways import InMemoryPubSubGateway
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory

from .terminal import CliError


def run_async[T](function: Callable[[], Coroutine[Any, Any, T]]) -> T:
    """Run one async step on its own event loop."""
    return asyncio.run(function())


async def get_setup_handlers() -> CommandHandlerFactory:
    """Get handlers, whether or not Lykke is set up."""
    return await CommandHandlerFactory.load(
        ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
        # Open apps listen to another process, so they see changes when they next load.
        uow_factory=SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway()),
    )


async def is_set_up() -> bool:
    """Whether Lykke has a password."""
    handlers = await get_setup_handlers()
    return await handlers.ro_repos.credentials_ro_repo.get() is not None


async def get_handlers() -> CommandHandlerFactory:
    """Get handlers. Query handlers come from their query_factory."""
    if not await is_set_up():
        raise CliError("Lykke isn't set up yet. Run `make setup` first.")
    return await get_setup_handlers()

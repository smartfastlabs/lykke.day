"""Handlers for the command line, outside of the running app."""

import asyncio
from collections.abc import Callable, Coroutine
from typing import Any

from lykke.infrastructure.gateways import InMemoryPubSubGateway, UserSettingsFile
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory

from .terminal import CliError


def run_async[T](function: Callable[[], Coroutine[Any, Any, T]]) -> T:
    """Run one async step on its own event loop."""
    return asyncio.run(function())


def get_setup_handlers() -> CommandHandlerFactory:
    """Get handlers, whether or not Lykke is set up."""
    return CommandHandlerFactory.load(
        ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
        # Open apps listen to another process, so they see changes when they next load.
        uow_factory=SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway()),
    )


def is_set_up() -> bool:
    """Whether `make setup` was ever finished."""
    return UserSettingsFile().is_saved()


def get_handlers() -> CommandHandlerFactory:
    """Get handlers. Query handlers come from their query_factory."""
    if not is_set_up():
        raise CliError("Lykke isn't set up yet. Run `make setup` first.")
    return get_setup_handlers()

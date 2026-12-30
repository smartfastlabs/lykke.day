"""Domain event infrastructure.

This module provides:
- Blinker signal for domain event dispatch
- Base class for creating event handlers
- Auto-registration of all event handlers
"""

from collections.abc import Callable

from lykke.application.gateways.settings_store_protocol import UserSettingsStoreProtocol
from lykke.application.handler_factory_protocols import (
    ReadOnlyRepositoryFactoryProtocol,
)
from lykke.application.unit_of_work import UnitOfWorkFactory
from lykke.domain.value_objects import UserSettings

from .handlers import (
    DomainEventHandler,
    TaskStatusLoggerHandler,
)
from .signals import domain_event_signal, send_domain_events


def register_all_handlers(
    ro_repo_factory: ReadOnlyRepositoryFactoryProtocol | None = None,
    uow_factory: UnitOfWorkFactory | None = None,
    user_settings_store: UserSettingsStoreProtocol | None = None,
    handler_factory: Callable[
        [
            type[DomainEventHandler],
            UserSettings,
            ReadOnlyRepositoryFactoryProtocol,
            UnitOfWorkFactory | None,
        ],
        DomainEventHandler,
    ]
    | None = None,
) -> None:
    """Register all domain event handler classes.

    All subclasses of DomainEventHandler are automatically tracked
    and will be registered when this function is called. Handler instances
    are created when events are dispatched.

    Args:
        ro_repo_factory: Factory for creating read-only repositories.
            Required if any handler needs to inject repositories or handlers.
        uow_factory: Factory for creating UnitOfWork instances.
            Required if any handler needs to inject command handlers.
        user_settings_store: Where each handler's settings come from.
    """
    DomainEventHandler.register_all_handlers(
        ro_repo_factory=ro_repo_factory,
        uow_factory=uow_factory,
        user_settings_store=user_settings_store,
        handler_factory=handler_factory,
    )


__all__ = [
    "DomainEventHandler",
    "TaskStatusLoggerHandler",
    "domain_event_signal",
    "register_all_handlers",
    "send_domain_events",
]

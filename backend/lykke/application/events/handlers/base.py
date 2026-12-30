"""Base class for domain event handlers."""

from abc import ABC, abstractmethod
from collections.abc import Callable
from typing import ClassVar

from loguru import logger

# Import signal here to avoid circular imports
from lykke.application.base_handler import BaseHandler
from lykke.application.events.signals import domain_event_signal
from lykke.application.gateways.settings_store_protocol import UserSettingsStoreProtocol
from lykke.application.handler_factory_protocols import (
    CommandHandlerFactoryProtocol,
    GatewayFactoryProtocol,
    ReadOnlyRepositoryFactoryProtocol,
)
from lykke.application.unit_of_work import UnitOfWorkFactory
from lykke.domain.events.base import DomainEvent
from lykke.domain.value_objects import UserSettings


class DomainEventHandler(ABC, BaseHandler):
    """Base class for domain event handlers with explicit dependency wiring.

    Subclasses declare which event types they handle via the `handles`
    class variable. Handlers are automatically registered and instantiated
    when events are dispatched.

    All concrete subclasses are automatically tracked and can be registered
    via `register_all_handlers()`. Repositories are exposed explicitly from the
    provided `ReadOnlyRepositories` instance.

    Example:
        class MyHandler(DomainEventHandler):
            handles = [TaskCompletedEvent]
            task_ro_repo: TaskRepositoryReadOnlyProtocol
            preview_day_handler: PreviewDayHandler

            async def handle(self, event: DomainEvent) -> None:
                # The settings are always available as self.user_settings
                # Access repositories and handlers directly (same pattern as BaseCommandHandler)
                tasks = await self.task_ro_repo.search(...)
                preview = await self.preview_day_handler.preview_day(...)

        # At startup, all handlers are auto-registered:
        DomainEventHandler.register_all_handlers(
            ro_repo_factory=ro_repo_factory,
            uow_factory=uow_factory
        )
    """

    handles: ClassVar[list[type[DomainEvent]]] = []

    # Registry of all concrete handler classes
    _handler_classes: ClassVar[list[type["DomainEventHandler"]]] = []

    # Factory references for creating handler instances (class variables)
    _class_ro_repo_factory: ClassVar[ReadOnlyRepositoryFactoryProtocol | None] = None
    _class_uow_factory: ClassVar[UnitOfWorkFactory | None] = None
    _class_user_settings_store: ClassVar[UserSettingsStoreProtocol | None] = None
    _class_handler_factory: ClassVar[
        Callable[
            [
                type["DomainEventHandler"],
                UserSettings,
                ReadOnlyRepositoryFactoryProtocol,
                UnitOfWorkFactory | None,
            ],
            "DomainEventHandler",
        ]
        | None
    ] = None

    def __init_subclass__(cls, **kwargs: object) -> None:
        """Track all concrete subclasses for auto-registration."""
        super().__init_subclass__(**kwargs)
        # Only register concrete classes (those with handles defined and not ABC)
        if cls.handles and not getattr(cls, "__abstractmethods__", None):
            DomainEventHandler._handler_classes.append(cls)

    def __init__(
        self,
        *,
        user_settings: UserSettings,
        repository_factory: ReadOnlyRepositoryFactoryProtocol,
        uow_factory: UnitOfWorkFactory | None = None,
        command_factory: CommandHandlerFactoryProtocol | None = None,
        gateway_factory: GatewayFactoryProtocol | None = None,
    ) -> None:
        """Initialize the event handler with explicit dependencies."""
        super().__init__(
            user_settings,
            command_factory=command_factory,
            gateway_factory=gateway_factory,
            uow_factory=uow_factory,
            repository_factory=repository_factory,
        )
        self._uow_factory = uow_factory

    @classmethod
    async def _dispatch_event(cls, *args: object, **kwargs: object) -> None:
        """Class-level dispatcher that creates handler instances for events.

        This method is connected to the blinker signal and creates handler instances
        when events are dispatched.

        Args:
            args/kwargs: Arguments from the signal (expects `sender` and `event`)
        """
        sender = kwargs.pop("sender", args[0] if args else None)
        event_obj = kwargs.get("event")
        if not isinstance(event_obj, DomainEvent):
            logger.warning(
                f"Received signal without DomainEvent payload; sender={getattr(sender, '__name__', sender)} kwargs={kwargs}",
            )
            return

        handler_classes = [
            handler_class
            for handler_class in cls._handler_classes
            if type(event_obj) in handler_class.handles
        ]
        if not handler_classes:
            return
        if cls._class_ro_repo_factory is None or cls._class_user_settings_store is None:
            logger.warning("No repositories or settings; cannot handle events")
            return
        user_settings = cls._class_user_settings_store.get()

        for handler_class in handler_classes:
            if cls._class_handler_factory is not None:
                handler = cls._class_handler_factory(
                    handler_class,
                    user_settings,
                    cls._class_ro_repo_factory,
                    cls._class_uow_factory,
                )
            else:
                handler = handler_class(
                    user_settings=user_settings,
                    repository_factory=cls._class_ro_repo_factory,
                    uow_factory=cls._class_uow_factory,
                )
            await handler.handle(event_obj)

    @classmethod
    def register_all_handlers(
        cls,
        ro_repo_factory: ReadOnlyRepositoryFactoryProtocol | None = None,
        uow_factory: UnitOfWorkFactory | None = None,
        user_settings_store: UserSettingsStoreProtocol | None = None,
        handler_factory: Callable[
            [
                type["DomainEventHandler"],
                UserSettings,
                ReadOnlyRepositoryFactoryProtocol,
                UnitOfWorkFactory | None,
            ],
            "DomainEventHandler",
        ]
        | None = None,
    ) -> None:
        """Register all tracked handler classes and connect them to the event signal.

        This method stores the factories as class variables and connects a single
        dispatcher to the event signal. Handler instances are created
        when events are dispatched.

        Args:
            ro_repo_factory: Factory for creating read-only repositories.
                Required if any handler needs to inject repositories or handlers.
            uow_factory: Factory for creating UnitOfWork instances.
                Required if any handler needs to inject command handlers.
            user_settings_store: Where each handler's settings come from.
        """
        # Store factories as class variables for use when creating handler instances
        cls._class_ro_repo_factory = ro_repo_factory
        cls._class_uow_factory = uow_factory
        cls._class_user_settings_store = user_settings_store
        cls._class_handler_factory = handler_factory

        # Connect the dispatcher to all event types handled by any registered handler
        event_types: set[type[DomainEvent]] = set()
        for handler_class in cls._handler_classes:
            event_types.update(handler_class.handles)

        # To avoid sender mismatches (and duplicate connections on reload),
        # connect the dispatcher once without a sender filter and handle
        # filtering inside _dispatch_event.
        domain_event_signal.disconnect(cls._dispatch_event)
        domain_event_signal.disconnect(cls._dispatch_event, sender=None)
        domain_event_signal.connect(cls._dispatch_event, weak=False)

    @classmethod
    def clear_registry(cls) -> None:
        """Clear the handler registry. Useful for testing."""
        cls._handler_classes.clear()

    @abstractmethod
    async def handle(self, event: DomainEvent) -> None:
        """Handle the domain event.

        Args:
            event: The domain event to handle
        """

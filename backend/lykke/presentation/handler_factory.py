"""Factories for creating command and query handlers consistently."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, TypeVar, cast, overload

from lykke.application.commands.base import BaseCommandHandler
from lykke.application.gateways.google_protocol import GoogleCalendarGatewayProtocol
from lykke.application.gateways.google_sign_in_protocol import (
    GoogleSignInGatewayProtocol,
)
from lykke.application.gateways.llm_gateway_factory_protocol import (
    LLMGatewayFactoryProtocol,
)
from lykke.application.gateways.lock_protocol import LockGatewayProtocol
from lykke.application.gateways.settings_store_protocol import (
    CredentialsStoreProtocol,
    UserSettingsStoreProtocol,
)
from lykke.application.gateways.web_push_protocol import WebPushGatewayProtocol
from lykke.application.queries.base import BaseQueryHandler
from lykke.infrastructure.gateways import (
    CredentialsFile,
    GoogleCalendarGateway,
    GoogleSignInGateway,
    InMemoryLockGateway,
    UserSettingsFile,
    WebPushGateway,
)

if TYPE_CHECKING:
    from lykke.application.events.handlers import DomainEventHandler
    from lykke.application.handler_factory_protocols import GatewayFactoryProtocol
    from lykke.application.unit_of_work import (
        ReadOnlyRepositories,
        ReadOnlyRepositoryFactory,
        UnitOfWorkFactory,
    )
    from lykke.domain.value_objects import UserSettings

QueryHandlerT = TypeVar("QueryHandlerT", bound=BaseQueryHandler)
CommandHandlerT = TypeVar("CommandHandlerT", bound=BaseCommandHandler)


def _default_google_gateway() -> GoogleCalendarGatewayProtocol:
    return GoogleCalendarGateway()


def _default_web_push_gateway() -> WebPushGatewayProtocol:
    return WebPushGateway()


def _default_llm_gateway_factory() -> LLMGatewayFactoryProtocol:
    from lykke.infrastructure.gateways.llm_gateway_factory import InfraLLMGatewayFactory

    return InfraLLMGatewayFactory()


def build_domain_event_handler(
    handler_class: type[DomainEventHandler],
    user_settings: UserSettings,
    repository_factory: ReadOnlyRepositoryFactory,
    uow_factory: UnitOfWorkFactory | None,
) -> DomainEventHandler:
    """Construct a domain event handler with outer-layer dependencies."""
    command_factory = None
    if uow_factory is not None:
        command_factory = CommandHandlerFactory(
            user_settings=user_settings,
            ro_repo_factory=repository_factory,
            uow_factory=uow_factory,
        )

    return handler_class(
        user_settings=user_settings,
        repository_factory=repository_factory,
        uow_factory=uow_factory,
        command_factory=command_factory,
        gateway_factory=command_factory,
    )


class QueryHandlerFactory:
    """Factory for query handlers with explicit dependency wiring."""

    def __init__(
        self,
        *,
        user_settings: UserSettings,
        ro_repo_factory: ReadOnlyRepositoryFactory,
        ro_repos: ReadOnlyRepositories | None = None,
        gateway_factory: GatewayFactoryProtocol | None = None,
    ) -> None:
        self.user_settings = user_settings
        self._ro_repo_factory = ro_repo_factory
        self._ro_repos = ro_repos or ro_repo_factory.create()
        self._gateway_factory = gateway_factory

    @property
    def ro_repos(self) -> ReadOnlyRepositories:
        return self._ro_repos

    @property
    def ro_repo_factory(self) -> ReadOnlyRepositoryFactory:
        return self._ro_repo_factory

    @property
    def gateway_factory(self) -> GatewayFactoryProtocol | None:
        return self._gateway_factory

    @overload
    def create(self, handler_class: type[QueryHandlerT]) -> QueryHandlerT: ...

    @overload
    def create(self, handler_class: type[object]) -> object: ...

    def create(self, handler_class: type[object]) -> object:
        handler_type = cast("type[BaseQueryHandler]", handler_class)
        return handler_type(
            user_settings=self.user_settings,
            command_factory=self,
            gateway_factory=self._gateway_factory,
            repository_factory=self._ro_repo_factory,
        )

    def can_create(self, handler_class: type[object]) -> bool:
        return issubclass(handler_class, BaseQueryHandler)


class CommandHandlerFactory:
    """Factory for command handlers with explicit dependency wiring."""

    def __init__(
        self,
        *,
        user_settings: UserSettings,
        ro_repo_factory: ReadOnlyRepositoryFactory,
        uow_factory: UnitOfWorkFactory,
        ro_repos: ReadOnlyRepositories | None = None,
        query_factory: QueryHandlerFactory | None = None,
        google_gateway_provider: (
            Callable[[], GoogleCalendarGatewayProtocol] | None
        ) = None,
        web_push_gateway_provider: Callable[[], WebPushGatewayProtocol] | None = None,
        llm_gateway_factory_provider: (
            Callable[[], LLMGatewayFactoryProtocol] | None
        ) = None,
    ) -> None:
        self.user_settings = user_settings
        self._ro_repo_factory = ro_repo_factory
        self.uow_factory = uow_factory
        self._ro_repos = ro_repos or ro_repo_factory.create()
        self.query_factory = query_factory or QueryHandlerFactory(
            user_settings=user_settings,
            ro_repo_factory=ro_repo_factory,
            ro_repos=self._ro_repos,
            gateway_factory=self,
        )
        self._google_gateway_provider = (
            google_gateway_provider or _default_google_gateway
        )
        self._web_push_gateway_provider = (
            web_push_gateway_provider or _default_web_push_gateway
        )
        self._llm_gateway_factory_provider = (
            llm_gateway_factory_provider or _default_llm_gateway_factory
        )
        self._google_gateway: GoogleCalendarGatewayProtocol | None = None
        self._web_push_gateway: WebPushGatewayProtocol | None = None
        self._llm_gateway_factory: LLMGatewayFactoryProtocol | None = None

    @property
    def ro_repos(self) -> ReadOnlyRepositories:
        return self._ro_repos

    @property
    def ro_repo_factory(self) -> ReadOnlyRepositoryFactory:
        return self._ro_repo_factory

    @classmethod
    def load(
        cls,
        *,
        ro_repo_factory: ReadOnlyRepositoryFactory,
        uow_factory: UnitOfWorkFactory,
    ) -> CommandHandlerFactory:
        """Create a factory whose handlers have the current settings."""
        return cls(
            user_settings=UserSettingsFile().get(),
            ro_repo_factory=ro_repo_factory,
            uow_factory=uow_factory,
        )

    @property
    def google_gateway(self) -> GoogleCalendarGatewayProtocol:
        if self._google_gateway is None:
            self._google_gateway = self._google_gateway_provider()
        return self._google_gateway

    @property
    def web_push_gateway(self) -> WebPushGatewayProtocol:
        if self._web_push_gateway is None:
            self._web_push_gateway = self._web_push_gateway_provider()
        return self._web_push_gateway

    @property
    def llm_gateway_factory(self) -> LLMGatewayFactoryProtocol:
        if self._llm_gateway_factory is None:
            self._llm_gateway_factory = self._llm_gateway_factory_provider()
        return self._llm_gateway_factory

    @overload
    def create(self, handler_class: type[CommandHandlerT]) -> CommandHandlerT: ...

    @overload
    def create(self, handler_class: type[object]) -> object: ...

    def create(self, handler_class: type[object]) -> object:
        gateway_provider = self._gateway_provider_for_type(handler_class)
        if gateway_provider is not None:
            return gateway_provider()
        handler_type = cast("type[BaseCommandHandler]", handler_class)
        return handler_type(
            user_settings=self.user_settings,
            uow_factory=self.uow_factory,
            command_factory=self,
            gateway_factory=self,
            repository_factory=self._ro_repo_factory,
        )

    def can_create(self, handler_class: type[object]) -> bool:
        if self._gateway_provider_for_type(handler_class) is not None:
            return True
        return issubclass(handler_class, BaseCommandHandler)

    def _gateway_provider_for_type(
        self, gateway_type: type[object]
    ) -> Callable[[], object] | None:
        return {
            GoogleCalendarGatewayProtocol: lambda: self.google_gateway,
            GoogleSignInGatewayProtocol: GoogleSignInGateway,
            LockGatewayProtocol: InMemoryLockGateway,
            UserSettingsStoreProtocol: UserSettingsFile,
            CredentialsStoreProtocol: CredentialsFile,
            WebPushGatewayProtocol: lambda: self.web_push_gateway,
            LLMGatewayFactoryProtocol: lambda: self.llm_gateway_factory,
        }.get(gateway_type)

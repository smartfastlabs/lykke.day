"""Factory dependencies for command/query handlers, for HTTP and WebSocket routes."""

from typing import Annotated, Any

from fastapi import Depends

from lykke.application.unit_of_work import ReadOnlyRepositoryFactory, UnitOfWorkFactory
from lykke.domain.value_objects import UserSettings
from lykke.presentation.handler_factory import (
    CommandHandlerFactory,
    QueryHandlerFactory,
)

from .services import (
    get_current_user_settings,
    get_read_only_repository_factory,
    get_unit_of_work_factory,
)


def create_query_handler(handler_class: type) -> Any:
    """Dependency factory that returns a ready-to-use query handler.

    Usage: handler: Annotated[MyHandler, Depends(create_query_handler(MyHandler))]
    """

    def _dependency(
        user_settings: Annotated[UserSettings, Depends(get_current_user_settings)],
        ro_repo_factory: Annotated[
            ReadOnlyRepositoryFactory, Depends(get_read_only_repository_factory)
        ],
        uow_factory: Annotated[UnitOfWorkFactory, Depends(get_unit_of_work_factory)],
    ) -> Any:
        command_factory = CommandHandlerFactory(
            user_settings=user_settings,
            ro_repo_factory=ro_repo_factory,
            uow_factory=uow_factory,
        )
        factory = QueryHandlerFactory(
            user_settings=user_settings,
            ro_repo_factory=ro_repo_factory,
            ro_repos=command_factory.ro_repos,
            gateway_factory=command_factory,
        )
        return factory.create(handler_class)

    return _dependency


def create_command_handler(handler_class: type) -> Any:
    """Dependency factory that returns a ready-to-use command handler.

    Usage: handler: Annotated[MyHandler, Depends(create_command_handler(MyHandler))]
    """

    def _dependency(
        user_settings: Annotated[UserSettings, Depends(get_current_user_settings)],
        ro_repo_factory: Annotated[
            ReadOnlyRepositoryFactory, Depends(get_read_only_repository_factory)
        ],
        uow_factory: Annotated[UnitOfWorkFactory, Depends(get_unit_of_work_factory)],
    ) -> Any:
        factory = CommandHandlerFactory(
            user_settings=user_settings,
            ro_repo_factory=ro_repo_factory,
            uow_factory=uow_factory,
        )
        return factory.create(handler_class)

    return _dependency

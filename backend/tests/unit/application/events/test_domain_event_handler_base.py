"""Unit tests for DomainEventHandler base behavior."""

from __future__ import annotations

from dataclasses import dataclass

import pytest
from dobles import InstanceDouble, allow

from lykke.application.events.handlers.base import DomainEventHandler
from lykke.application.unit_of_work import ReadOnlyRepositoryFactory, UnitOfWorkFactory
from lykke.domain.events.base import DomainEvent
from lykke.infrastructure.gateways import UserSettingsFile
from tests.support.dobles import create_read_only_repos_double


@dataclass(frozen=True, kw_only=True)
class _TestEvent(DomainEvent):
    payload: str


@pytest.mark.asyncio
async def test_dispatch_ignores_non_domain_event() -> None:
    DomainEventHandler.clear_registry()

    await DomainEventHandler._dispatch_event(sender=None, event="not-an-event")


@pytest.mark.asyncio
async def test_dispatch_warns_when_ro_repo_factory_missing() -> None:
    DomainEventHandler.clear_registry()

    class _Handler(DomainEventHandler):
        handles = [_TestEvent]

        async def handle(self, event: DomainEvent) -> None:
            raise AssertionError("Should not be called without ro_repo_factory")

    DomainEventHandler.register_all_handlers(
        ro_repo_factory=None,
        uow_factory=None,
    )
    event = _TestEvent(payload="ping")

    await DomainEventHandler._dispatch_event(sender=None, event=event)


@pytest.mark.asyncio
async def test_dispatch_event_creates_handler_instances() -> None:
    DomainEventHandler.clear_registry()
    handled: list[DomainEvent] = []

    class _Handler(DomainEventHandler):
        handles = [_TestEvent]

        async def handle(self, event: DomainEvent) -> None:
            handled.append(event)

    ro_repos = create_read_only_repos_double()
    ro_factory = InstanceDouble(
        f"{ReadOnlyRepositoryFactory.__module__}.{ReadOnlyRepositoryFactory.__name__}"
    )
    allow(ro_factory).create.and_return(ro_repos)
    uow_factory = InstanceDouble(
        f"{UnitOfWorkFactory.__module__}.{UnitOfWorkFactory.__name__}"
    )

    DomainEventHandler.register_all_handlers(
        ro_repo_factory=ro_factory,
        uow_factory=uow_factory,
        user_settings_store=UserSettingsFile(),
    )

    event = _TestEvent(payload="ping")
    await DomainEventHandler._dispatch_event(sender=None, event=event)

    assert handled == [event]


def test_clear_registry_resets_handlers() -> None:
    DomainEventHandler.clear_registry()

    class _Handler(DomainEventHandler):
        handles = [_TestEvent]

        async def handle(self, event: DomainEvent) -> None:
            raise AssertionError("Should not be invoked in this test")

    assert DomainEventHandler._handler_classes

    DomainEventHandler.clear_registry()

    assert DomainEventHandler._handler_classes == []


def test_init_subclass_skips_handlers_without_handles() -> None:
    DomainEventHandler.clear_registry()

    class _Handler(DomainEventHandler):
        handles: list[type[DomainEvent]] = []

        async def handle(self, event: DomainEvent) -> None:
            raise AssertionError("Not used")

    assert DomainEventHandler._handler_classes == []

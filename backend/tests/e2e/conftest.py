"""Fixtures for e2e tests - full API tests with test client."""

import datetime

import pytest
from fastapi.testclient import TestClient

from lykke.app import app
from lykke.application.commands.auth import (
    CreateLoginCodeCommand,
    CreateLoginCodeHandler,
    SetUpCommand,
    SetUpHandler,
)
from lykke.application.commands.day import ScheduleDayCommand, ScheduleDayHandler
from lykke.core.utils.device_tokens import generate_device_token, hash_device_token
from lykke.domain.entities import DeviceSessionEntity
from lykke.domain.entities.day_template import DayTemplateEntity
from lykke.domain.value_objects import UserSettings
from lykke.infrastructure.gateways import InMemoryPubSubGateway, UserSettingsFile
from lykke.infrastructure.repositories import (
    DayTemplateRepository,
    DeviceSessionRepository,
)
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.api.routers.dependencies.device import COOKIE_NAME
from lykke.presentation.handler_factory import CommandHandlerFactory
from tests.support.background import RecordingBackground


async def _get_handlers() -> CommandHandlerFactory:
    return CommandHandlerFactory.load(
        ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
        uow_factory=SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway()),
    )


@pytest.fixture
def get_handlers():
    """Get handlers, as the command line would."""
    return _get_handlers


@pytest.fixture
def set_up():
    """Set Lykke up, and return a code to sign in with."""

    async def _set_up() -> str:
        handlers = await _get_handlers()
        await handlers.create(SetUpHandler).handle(SetUpCommand(name="Sam"))
        created = await handlers.create(CreateLoginCodeHandler).handle(
            CreateLoginCodeCommand()
        )
        return created.code

    return _set_up


@pytest.fixture
def test_client():
    """FastAPI TestClient for e2e tests."""
    with TestClient(app) as client:
        app.state.background = RecordingBackground()
        yield client


@pytest.fixture
def background(test_client) -> RecordingBackground:
    """What routes started in the background, which doesn't run by itself in tests."""
    return test_client.app.state.background


async def schedule_day(date: datetime.date) -> None:
    """Schedule a day, so that there is one to test with."""
    handlers = await _get_handlers()
    await handlers.create(ScheduleDayHandler).handle(ScheduleDayCommand(date=date))


@pytest.fixture
def authenticated_client(test_client):
    """Test client signed in through a real device session."""

    async def _authenticated_client() -> TestClient:
        UserSettingsFile().save(UserSettings(name="Test"))
        await DayTemplateRepository().put(DayTemplateEntity(slug="default"))
        token = generate_device_token()
        await DeviceSessionRepository().insert(
            DeviceSessionEntity(token_hash=hash_device_token(token), name="Test device")
        )
        test_client.cookies.set(COOKIE_NAME, token)
        return test_client

    return _authenticated_client


@pytest.fixture
def create_entity_with_uow(test_client):
    """Create entities through a unit of work, so that open apps hear about them."""

    async def _create_entity(entity) -> None:
        uow_factory = SqlAlchemyUnitOfWorkFactory(
            pubsub_gateway=test_client.app.state.pubsub_gateway
        )
        async with uow_factory.create() as uow:
            await uow.create(entity)

    return _create_entity

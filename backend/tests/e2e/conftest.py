"""Fixtures for e2e tests - full API tests with test client."""

import datetime
from datetime import time
from uuid import UUID, uuid4

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import update

from lykke.app import app
from lykke.application.commands.auth import SetUpOwnerCommand, SetUpOwnerHandler
from lykke.application.commands.day import ScheduleDayCommand, ScheduleDayHandler
from lykke.core.utils.device_tokens import generate_device_token, hash_device_token
from lykke.domain.entities import DeviceSessionEntity, UserEntity
from lykke.domain.entities.day_template import DayTemplateEntity
from lykke.domain.value_objects.user import UserSetting
from lykke.infrastructure.database.tables import users_tbl
from lykke.infrastructure.database.utils import get_engine, reset_engine
from lykke.infrastructure.gateways import InMemoryPubSubGateway
from lykke.infrastructure.repositories import DayTemplateRepository, DeviceSessionRepository
from lykke.infrastructure.repository_factories import SqlAlchemyReadOnlyRepositoryFactory
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from lykke.presentation.api.routers.dependencies.user import COOKIE_NAME
from lykke.presentation.handler_factory import CommandHandlerFactory
from tests.support.background import RecordingBackground


@pytest.fixture
def setup_test_user_day_template():
    """Fixture that returns a function to create a test user with DayTemplate."""

    async def _setup():
        """Create a test user with default DayTemplate."""
        identity_access = UnauthenticatedIdentityAccess()
        test_user = UserEntity(
            name="Test",
            settings=UserSetting(),
        )
        await identity_access.create_user(test_user)

        day_template_repo = DayTemplateRepository(user=test_user)

        # Create default template (UUID will be auto-generated)
        default_template = DayTemplateEntity(
            user_id=test_user.id,
            slug="default",
        )
        await day_template_repo.put(default_template)
        return test_user

    return _setup


@pytest.fixture
def owner_password():
    """Set Lykke up as its owner would, and return the password."""

    async def _owner_password() -> str:
        await reset_engine()
        async with get_engine().begin() as conn:
            await conn.execute(update(users_tbl).values(hashed_password=None))
        handler = SetUpOwnerHandler(
            identity_access=UnauthenticatedIdentityAccess(),
            uow_factory=SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway()),
        )
        return await handler.handle(SetUpOwnerCommand(name="Owner"))

    return _owner_password


@pytest.fixture
def owner_handlers():
    """The owner's handlers, as the command line would use them."""

    async def _owner_handlers() -> CommandHandlerFactory:
        [owner] = await UnauthenticatedIdentityAccess().list_active_users()
        return CommandHandlerFactory(
            user=owner,
            ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
            uow_factory=SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway()),
        )

    return _owner_handlers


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


async def schedule_day_for_user(user_id: UUID, date: datetime.date) -> None:
    """Helper function to schedule a day for a user in tests.

    This is used instead of the removed HTTP endpoint to ensure days exist
    before creating tasks or testing other functionality.
    """
    identity_access = UnauthenticatedIdentityAccess()
    user = await identity_access.get_user_by_id(user_id)
    if user is None:
        raise ValueError(f"User {user_id} not found")
    ro_repo_factory = SqlAlchemyReadOnlyRepositoryFactory()
    uow_factory = SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway())
    schedule_handler = CommandHandlerFactory(
        user=user,
        ro_repo_factory=ro_repo_factory,
        uow_factory=uow_factory,
    ).create(ScheduleDayHandler)
    await schedule_handler.handle(ScheduleDayCommand(date=date))


@pytest.fixture
def authenticated_client(test_client, setup_test_user_day_template):
    """Test client signed in as a new user, through a real device session."""

    async def _authenticated_client():
        """Return authenticated test client and user."""
        await reset_engine()
        user = await setup_test_user_day_template()
        token = generate_device_token()
        await DeviceSessionRepository(user=user).insert(
            DeviceSessionEntity(
                user_id=user.id, token_hash=hash_device_token(token), name="Test device"
            )
        )
        test_client.cookies.set(COOKIE_NAME, token)
        return test_client, user

    return _authenticated_client


@pytest.fixture
def create_entity_with_uow(test_client):
    """Helper fixture to create entities through UOW so events are broadcast.

    When tests create entities directly via repository.put(), no websocket events are
    broadcast. This helper ensures entities are properly created
    through the UOW so that:
    1. Domain events are emitted
    2. entity-changes stream messages are published for WebSocket tests
    """

    async def _create_entity(entity, user):
        """Create an entity through the UOW.

        Args:
            entity: The entity to create (with create() already called)
            user: The user entity for the UOW
        """
        uow_factory = SqlAlchemyUnitOfWorkFactory(
            pubsub_gateway=test_client.app.state.pubsub_gateway
        )

        # Use UOW to create entity
        async with uow_factory.create(user) as uow:
            # Entity should already have EntityCreatedEvent from create()
            # If not, call create() on it
            if not hasattr(entity, "_events") or not entity._events:
                entity.create()
            uow.add(entity)
            # UOW commit will broadcast domain/entity change messages

    return _create_entity



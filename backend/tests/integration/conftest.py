"""Fixtures for integration tests, which use a real database."""

from uuid import UUID, uuid4

import pytest

from lykke.domain.entities import AuthTokenEntity, CalendarEntity
from lykke.domain.entities.day_template import DayTemplateEntity
from lykke.infrastructure.gateways import InMemoryPubSubGateway
from lykke.infrastructure.repositories import (
    AuthTokenRepository,
    BrainDumpRepository,
    CalendarEntryRepository,
    CalendarRepository,
    DayRepository,
    DayTemplateRepository,
    DeviceSessionRepository,
    FactoidRepository,
    MessageRepository,
    PushSubscriptionRepository,
    RoutineDefinitionRepository,
    TacticRepository,
    TaskDefinitionRepository,
    TaskRepository,
    TimeBlockDefinitionRepository,
    TriggerRepository,
)
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory
from tests.support.background import RecordingBackground


@pytest.fixture
def background() -> RecordingBackground:
    return RecordingBackground()


@pytest.fixture
def pubsub() -> InMemoryPubSubGateway:
    return InMemoryPubSubGateway()


@pytest.fixture
def handlers(user_settings, background, pubsub) -> CommandHandlerFactory:
    """Handlers that use the real database."""
    return CommandHandlerFactory(
        user_settings=user_settings,
        ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
        uow_factory=SqlAlchemyUnitOfWorkFactory(
            pubsub_gateway=pubsub, background=background
        ),
    )


@pytest.fixture
async def setup_day_templates() -> None:
    """Create default and weekend day templates."""
    for slug in ("default", "weekend"):
        await DayTemplateRepository().put(DayTemplateEntity(slug=slug))


@pytest.fixture
def day_repo() -> DayRepository:
    return DayRepository()


@pytest.fixture
def brain_dump_repo() -> BrainDumpRepository:
    return BrainDumpRepository()


@pytest.fixture
def day_template_repo() -> DayTemplateRepository:
    return DayTemplateRepository()


@pytest.fixture
def calendar_entry_repo() -> CalendarEntryRepository:
    return CalendarEntryRepository()


@pytest.fixture
def task_repo() -> TaskRepository:
    return TaskRepository()


@pytest.fixture
def calendar_repo() -> CalendarRepository:
    return CalendarRepository()


@pytest.fixture
def auth_token_repo() -> AuthTokenRepository:
    return AuthTokenRepository()


@pytest.fixture
def push_subscription_repo() -> PushSubscriptionRepository:
    return PushSubscriptionRepository()


@pytest.fixture
def device_session_repo() -> DeviceSessionRepository:
    return DeviceSessionRepository()


@pytest.fixture
def routine_definition_repo() -> RoutineDefinitionRepository:
    return RoutineDefinitionRepository()


@pytest.fixture
def task_definition_repo() -> TaskDefinitionRepository:
    return TaskDefinitionRepository()


@pytest.fixture
def time_block_definition_repo() -> TimeBlockDefinitionRepository:
    return TimeBlockDefinitionRepository()


@pytest.fixture
def tactic_repo() -> TacticRepository:
    return TacticRepository()


@pytest.fixture
def trigger_repo() -> TriggerRepository:
    return TriggerRepository()


@pytest.fixture
def message_repo() -> MessageRepository:
    return MessageRepository()


@pytest.fixture
def factoid_repo() -> FactoidRepository:
    return FactoidRepository()


@pytest.fixture
def create_auth_token(auth_token_repo):
    """Factory to create auth tokens."""

    async def _create_auth_token(
        *, platform: str = "google", token: str = "test_token"
    ) -> AuthTokenEntity:
        return await auth_token_repo.put(
            AuthTokenEntity(platform=platform, token=token)
        )

    return _create_auth_token


@pytest.fixture
def create_calendar(calendar_repo, create_auth_token):
    """Factory to create calendars with valid auth tokens."""

    async def _create_calendar(
        *,
        auth_token_id: UUID | None = None,
        calendar_id: UUID | None = None,
        name: str = "Test Calendar",
        platform: str = "google",
        platform_id: str | None = None,
    ) -> CalendarEntity:
        if auth_token_id is None:
            auth_token_id = (await create_auth_token(platform=platform)).id
        return await calendar_repo.put(
            CalendarEntity(
                id=calendar_id,
                name=name,
                auth_token_id=auth_token_id,
                platform=platform,
                platform_id=platform_id or f"calendar-{uuid4()}",
            )
        )

    return _create_calendar

"""Work that starts after a commit, with a new day or after a restart."""

from datetime import UTC, datetime, timedelta

import pytest

from lykke.application.background import run_after_commit
from lykke.application.commands.brain_dump import ProcessBrainDumpCommand
from lykke.application.commands.day import StartNewDayCommand, StartNewDayHandler
from lykke.application.commands.message import ProcessChatMessageCommand
from lykke.application.queries.get_unfinished_commands import (
    GetUnfinishedCommandsHandler,
    GetUnfinishedCommandsQuery,
)
from lykke.core.utils.dates import get_current_date
from lykke.domain import value_objects
from lykke.domain.entities import BrainDumpEntity, MessageEntity
from lykke.infrastructure.gateways import InMemoryPubSubGateway
from lykke.infrastructure.repository_factories import SqlAlchemyReadOnlyRepositoryFactory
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
def handlers(test_user, background, pubsub) -> CommandHandlerFactory:
    return CommandHandlerFactory(
        user=test_user,
        ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
        uow_factory=SqlAlchemyUnitOfWorkFactory(
            pubsub_gateway=pubsub, background=background
        ),
    )


@pytest.mark.asyncio
async def test_commands_wait_for_the_outer_unit_of_work(
    handlers, background, test_user
) -> None:
    async with handlers.uow_factory.create(test_user):
        async with handlers.uow_factory.create(test_user):
            run_after_commit(StartNewDayCommand())
        assert background.commands == []
    assert background.commands == [StartNewDayCommand()]


@pytest.mark.asyncio
async def test_commands_are_dropped_when_nothing_was_saved(
    handlers, background, test_user
) -> None:
    with pytest.raises(ValueError, match="No"):
        async with handlers.uow_factory.create(test_user):
            run_after_commit(StartNewDayCommand())
            raise ValueError("No")
    assert background.commands == []


@pytest.mark.asyncio
async def test_a_new_day_is_announced_even_if_it_was_already_scheduled(
    handlers, pubsub, setup_day_templates, day_repo
) -> None:
    await setup_day_templates
    start = handlers.create(StartNewDayHandler)

    async with pubsub.subscribe("domain-events") as events:
        for _ in range(2):
            await start.handle(StartNewDayCommand())
            names = []
            while event := await events.get_message(timeout=0.05):
                names.append(event["event_type"].rsplit(".", 1)[-1])
            assert names.count("NewDayEvent") == 1

    [day] = await day_repo.all()
    assert day.date == get_current_date()


@pytest.mark.asyncio
async def test_finds_messages_and_brain_dumps_that_were_cut_short(
    handlers, test_user, message_repo, brain_dump_repo
) -> None:
    today = get_current_date()

    def message(role: str, **fields) -> MessageEntity:
        return MessageEntity(
            user_id=test_user.id,
            role=value_objects.MessageRole(role),
            type=value_objects.MessageType.CHAT_INBOUND
            if role == "user"
            else value_objects.MessageType.CHAT_OUTBOUND,
            content="Hello",
            **fields,
        )

    answered = message("user")
    unanswered = message("user")
    old = message("user", created_at=datetime.now(UTC) - timedelta(days=2))
    reply = message("assistant", meta={"in_reply_to_message_id": str(answered.id)})
    for item in (answered, unanswered, old, reply):
        await message_repo.put(item)
    waiting = BrainDumpEntity(user_id=test_user.id, date=today, text="Call mom")
    done = BrainDumpEntity(
        user_id=test_user.id,
        date=today,
        text="Done",
        status=value_objects.BrainDumpStatus.COMPLETE,
    )
    for item in (waiting, done):
        await brain_dump_repo.put(item)

    unfinished = handlers.query_factory.create(GetUnfinishedCommandsHandler)

    assert await unfinished.handle(GetUnfinishedCommandsQuery()) == [
        ProcessChatMessageCommand(message_id=unanswered.id),
        ProcessBrainDumpCommand(date=today, item_id=waiting.id),
    ]

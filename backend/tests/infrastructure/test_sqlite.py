"""What Lykke relies on SQLite for."""

import asyncio
import subprocess
import sys
from datetime import UTC, datetime, timedelta, timezone

import pytest
from sqlalchemy.exc import IntegrityError

from lykke.domain import value_objects
from lykke.domain.entities import CalendarEntity, MessageEntity, UserEntity
from lykke.infrastructure.gateways import InMemoryPubSubGateway
from lykke.infrastructure.repositories import CalendarRepository, MessageRepository
from lykke.infrastructure.single_instance import only_instance
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory


@pytest.fixture
def uow_factory():
    return SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway())


@pytest.mark.asyncio
async def test_saving_takes_turns_and_reading_does_not_wait(
    test_user, uow_factory
) -> None:
    """Nobody loses an update, and nobody has to deal with a busy database."""

    async def add_letter(letter: str) -> None:
        async with uow_factory.create(test_user):
            message = await repo.get(shared.id)
            await asyncio.sleep(0.01)
            await repo.put(message.clone(content=message.content + letter))

    repo = MessageRepository(user=test_user)
    shared = MessageEntity(
        user_id=test_user.id,
        role=value_objects.MessageRole.USER,
        type=value_objects.MessageType.CHAT_INBOUND,
        content="",
    )
    await repo.put(shared)

    saving = asyncio.gather(*(add_letter(letter) for letter in "abcdefgh"))
    await asyncio.sleep(0.015)
    during = (await asyncio.wait_for(repo.get(shared.id), 1)).content
    await saving

    assert len(during) < 8
    assert sorted((await repo.get(shared.id)).content) == list("abcdefgh")


@pytest.mark.asyncio
async def test_times_are_stored_and_compared_in_utc(test_user) -> None:
    repo = MessageRepository(user=test_user)
    noon = datetime(2025, 11, 27, 12, tzinfo=UTC)
    chicago = noon.astimezone(timezone(timedelta(hours=-6)))
    await repo.put(
        MessageEntity(
            user_id=test_user.id,
            role=value_objects.MessageRole.USER,
            type=value_objects.MessageType.CHAT_INBOUND,
            content="Hello",
            created_at=chicago,
        )
    )

    [message] = await repo.all()
    assert message.created_at == noon
    assert message.created_at.tzinfo is UTC

    async def count(since: datetime) -> int:
        query = value_objects.MessageQuery(created_after=since)
        return len(await repo.search(query))

    assert await count(chicago - timedelta(minutes=1)) == 1
    assert await count(chicago + timedelta(minutes=1)) == 0


@pytest.mark.asyncio
async def test_references_are_checked(test_user) -> None:
    calendar = CalendarEntity(
        user_id=test_user.id,
        name="Mine",
        platform="google",
        platform_id="me",
        auth_token_id=UserEntity(name="Not a token").id,
    )
    with pytest.raises(IntegrityError):
        await CalendarRepository(user=test_user).put(calendar)


def test_lykke_runs_only_once(database) -> None:
    script = (
        "from pathlib import Path\n"
        "from lykke.core.config import settings\n"
        "from lykke.infrastructure.single_instance import only_instance\n"
        f"settings.DATABASE_PATH = Path({str(database)!r})\n"
        "with only_instance(): print('started')\n"
    )

    def start_another() -> subprocess.CompletedProcess[str]:
        return subprocess.run(
            [sys.executable, "-c", script], capture_output=True, text=True, check=False
        )

    with only_instance():
        assert "already running" in start_another().stderr
    assert start_another().stdout == "started\n"

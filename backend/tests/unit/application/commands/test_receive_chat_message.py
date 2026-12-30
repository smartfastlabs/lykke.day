"""Unit tests for ReceiveChatMessageHandler."""


import pytest

from lykke.application.background import collect_commands
from lykke.application.commands.message import (
    ProcessChatMessageCommand,
    ReceiveChatMessageCommand,
    ReceiveChatMessageHandler,
)
from lykke.domain import value_objects
from lykke.domain.value_objects import UserSettings
from tests.support.dobles import (
    create_read_only_repos_double,
    create_uow_double,
    create_uow_factory_double,
)


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self) -> object:
        return self._ro_repos


@pytest.mark.asyncio
async def test_saves_the_message_and_schedules_the_assistant() -> None:

    ro_repos = create_read_only_repos_double()
    uow = create_uow_double()
    uow_factory = create_uow_factory_double(uow)

    user_settings = UserSettings(name="Test")
    handler = ReceiveChatMessageHandler(
        user_settings=user_settings,
        uow_factory=uow_factory,
        repository_factory=_RepositoryFactory(ro_repos),
    )

    with collect_commands() as commands:
        result = await handler.handle(
            ReceiveChatMessageCommand(content="hello")
        )

    assert result.type == value_objects.MessageType.CHAT_INBOUND
    assert uow.added
    assert uow.added[0].type == value_objects.MessageType.CHAT_INBOUND
    assert uow.added[0].triggered_by == "chat"
    assert commands == [ProcessChatMessageCommand(message_id=result.id)]

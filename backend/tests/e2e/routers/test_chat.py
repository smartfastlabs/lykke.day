"""Chatting with the assistant, from the message box to the live reply."""

from uuid import UUID

import pytest

from lykke.application.commands.message import (
    ProcessChatMessageCommand,
    ProcessChatMessageHandler,
)
from lykke.application.gateways.llm_protocol import LLMTool, LLMToolRunResult
from lykke.domain import value_objects
from lykke.infrastructure.gateways import RedisPubSubGateway
from lykke.infrastructure.repositories import MessageRepository, TaskRepository
from lykke.infrastructure.repository_factories import SqlAlchemyReadOnlyRepositoryFactory
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory
from lykke.presentation.workers.tasks.chat import process_chat_message_task


class _Model:
    """A model that always adds one task."""

    async def preview_usecase(self, *_args, **_kwargs):
        return {}

    async def run_usecase(self, _system, _ask, tools: list[LLMTool], **_kwargs):
        add_task = next(tool for tool in tools if tool.name == "add_task")
        await add_task.callback(
            name="Call mom",
            category=value_objects.TaskCategory.FAMILY,
            message="Added it to today.",
        )
        return LLMToolRunResult(tool_results=[])


class _ModelFactory:
    def create_gateway(self, _provider):
        return _Model()


def _is_reply(change: dict) -> bool:
    data = change["entity_data"] or {}
    return change["entity_type"] == "message" and data.get("role") == "assistant"


@pytest.fixture
def queued(monkeypatch):
    """Messages handed to the background worker."""
    jobs: list[dict[str, UUID]] = []

    async def kiq(**kwargs):
        jobs.append(kwargs)

    monkeypatch.setattr(process_chat_message_task, "kiq", kiq)
    return jobs


@pytest.mark.asyncio
async def test_a_message_creates_a_task_and_a_live_reply(authenticated_client, queued):
    client, user = await authenticated_client()
    client.put("/me", json={"settings": {"llm_provider": "openai"}})

    with client.websocket_connect("/days/today/context") as socket:
        socket.send_json({"type": "sync_request"})
        while not socket.receive_json().get("sync_complete"):
            pass

        sent = client.post("/me/messages", json={"content": "Remind me to call mom"})
        assert sent.status_code == 201
        assert sent.json()["role"] == "user"
        assert queued == [{"user_id": user.id, "message_id": UUID(sent.json()["id"])}]

        # Run the background job here, with a scripted model.
        gateway = RedisPubSubGateway()
        owner = await UnauthenticatedIdentityAccess().get_user_by_id(user.id)
        handler = CommandHandlerFactory(
            user=owner,
            ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
            uow_factory=SqlAlchemyUnitOfWorkFactory(pubsub_gateway=gateway),
            llm_gateway_factory_provider=_ModelFactory,
        ).create(ProcessChatMessageHandler)
        await handler.handle(ProcessChatMessageCommand(message_id=queued[0]["message_id"]))
        await gateway.close()

        live = []
        while not any(_is_reply(change) for change in live):
            live += socket.receive_json().get("changes") or []

    assert "task" in {change["entity_type"] for change in live}
    reply = next(change for change in live if _is_reply(change))
    assert reply["entity_data"]["content"] == "Added it to today."
    assert "Call mom" in {task.name for task in await TaskRepository(user=user).all()}
    assert len(await MessageRepository(user=user).all()) == 2


@pytest.mark.asyncio
@pytest.mark.parametrize("content", ["", "   ", "x" * 10_001])
async def test_rejects_empty_and_huge_messages(authenticated_client, queued, content):
    client, _ = await authenticated_client()

    assert client.post("/me/messages", json={"content": content}).status_code == 422
    assert queued == []

"""Chat message background worker tasks."""

from typing import Protocol
from uuid import UUID

from loguru import logger

from lykke.application.commands.message import ProcessChatMessageCommand
from lykke.application.unit_of_work import ReadOnlyRepositoryFactory, UnitOfWorkFactory
from lykke.infrastructure.gateways import RedisPubSubGateway
from lykke.infrastructure.workers.config import broker

from .common import (
    get_process_chat_message_handler,
    get_read_only_repository_factory,
    get_unit_of_work_factory,
    load_user,
)


class _ChatMessageHandler(Protocol):
    async def handle(self, command: ProcessChatMessageCommand) -> None: ...


@broker.task  # type: ignore[untyped-decorator]
async def process_chat_message_task(
    user_id: UUID,
    message_id: UUID,
    *,
    handler: _ChatMessageHandler | None = None,
    uow_factory: UnitOfWorkFactory | None = None,
    ro_repo_factory: ReadOnlyRepositoryFactory | None = None,
    pubsub_gateway: RedisPubSubGateway | None = None,
) -> None:
    """Process a chat message for a specific user."""
    logger.info(
        f"Starting chat message processing for user {user_id} message {message_id}"
    )

    pubsub_gateway = pubsub_gateway or RedisPubSubGateway()
    try:
        if handler is None:
            try:
                user = await load_user(user_id)
            except Exception:
                logger.warning(f"User not found for chat message task {user_id}")
                return
            handler = get_process_chat_message_handler(
                user=user,
                uow_factory=uow_factory or get_unit_of_work_factory(pubsub_gateway),
                ro_repo_factory=ro_repo_factory or get_read_only_repository_factory(),
            )

        try:
            await handler.handle(ProcessChatMessageCommand(message_id=message_id))
            logger.debug(
                f"Chat message processing completed for user {user_id} message {message_id}",
            )
        except Exception:  # pylint: disable=broad-except
            logger.exception(
                f"Error processing chat message for user {user_id} message {message_id}",
            )
    finally:
        await pubsub_gateway.close()

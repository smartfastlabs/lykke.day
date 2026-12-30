"""Command to store a message sent from the app."""

from dataclasses import dataclass

from loguru import logger

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.worker_schedule import get_current_workers_to_schedule
from lykke.core.utils.dates import get_current_date
from lykke.domain import value_objects
from lykke.domain.entities import MessageEntity
from lykke.domain.events.ai_chat_events import MessageReceivedEvent


@dataclass(frozen=True)
class ReceiveChatMessageCommand(Command):
    """Command to save a message and have the assistant answer it."""

    content: str


class ReceiveChatMessageHandler(
    BaseCommandHandler[ReceiveChatMessageCommand, MessageEntity]
):
    """Save a message from the user, and schedule the assistant once it is stored."""

    async def handle(self, command: ReceiveChatMessageCommand) -> MessageEntity:
        """Store the message and emit domain events."""
        async with self.new_uow() as uow:
            message = MessageEntity(
                user_id=self.user.id,
                role=value_objects.MessageRole.USER,
                type=value_objects.MessageType.CHAT_INBOUND,
                content=command.content,
                triggered_by="chat",
                date=get_current_date(self.user.settings.timezone),
            )
            message.create()
            message.add_event(
                MessageReceivedEvent(
                    user_id=self.user.id,
                    message_id=message.id,
                    role=message.role.value,
                    content_preview=message.get_content_preview(),
                )
            )
            uow.add(message)

            workers_to_schedule = get_current_workers_to_schedule()
            if workers_to_schedule is None:
                logger.warning(
                    f"No post-commit worker scheduler available for message {message.id}",
                )
                return message
            workers_to_schedule.schedule_process_chat_message(
                user_id=self.user.id,
                message_id=message.id,
            )
            return message

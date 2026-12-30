"""Query to find background work that was cut short."""

from dataclasses import dataclass
from datetime import UTC, datetime, timedelta

from lykke.application.commands.base import Command
from lykke.application.commands.brain_dump import ProcessBrainDumpCommand
from lykke.application.commands.message import ProcessChatMessageCommand
from lykke.application.queries.base import BaseQueryHandler, Query
from lykke.application.repositories import (
    BrainDumpRepositoryReadOnlyProtocol,
    MessageRepositoryReadOnlyProtocol,
)
from lykke.domain import value_objects

# Answering something older would only be confusing.
_MAX_AGE = timedelta(days=1)


@dataclass(frozen=True)
class GetUnfinishedCommandsQuery(Query):
    """Query to find background work that was cut short, such as by a restart."""


class GetUnfinishedCommandsHandler(
    BaseQueryHandler[GetUnfinishedCommandsQuery, list[Command]]
):
    """Finds recent messages without an answer, and brain dumps nothing looked at."""

    message_ro_repo: MessageRepositoryReadOnlyProtocol
    brain_dump_ro_repo: BrainDumpRepositoryReadOnlyProtocol

    async def handle(self, query: GetUnfinishedCommandsQuery) -> list[Command]:
        """Get the commands to run again, oldest first."""
        since = datetime.now(UTC) - _MAX_AGE
        messages = await self.message_ro_repo.search(
            value_objects.MessageQuery(created_after=since, order_by="created_at")
        )
        answered = {message.meta.get("in_reply_to_message_id") for message in messages}
        brain_dumps = await self.brain_dump_ro_repo.search(
            value_objects.BrainDumpQuery(created_after=since, order_by="created_at")
        )
        return [
            *(
                ProcessChatMessageCommand(message_id=message.id)
                for message in messages
                if message.type == value_objects.MessageType.CHAT_INBOUND
                and message.llm_run_result is None
                and str(message.id) not in answered
            ),
            *(
                ProcessBrainDumpCommand(date=item.date, item_id=item.id)
                for item in brain_dumps
                if item.status == value_objects.BrainDumpStatus.ACTIVE
                and item.llm_run_result is None
            ),
        ]

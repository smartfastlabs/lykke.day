"""The assistant's side of the chat: turn a message into actions and a reply.

Runs in the background once the message has been saved. Replies reach open apps
through live updates.
"""

from __future__ import annotations

from dataclasses import dataclass
from datetime import time
from typing import TYPE_CHECKING, Literal
from uuid import UUID

from loguru import logger

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.commands.day.add_alarm import (
    AddAlarmToDayCommand,
    AddAlarmToDayHandler,
)
from lykke.application.commands.task import (
    CreateAdhocTaskCommand,
    CreateAdhocTaskHandler,
    RecordTaskActionCommand,
    RecordTaskActionHandler,
)
from lykke.application.gateways.llm_gateway_factory_protocol import (
    LLMGatewayFactoryProtocol,
)
from lykke.application.gateways.llm_protocol import LLMTool
from lykke.application.llm import LLMHandlerMixin, LLMRunResult, UseCasePromptInput
from lykke.application.queries.get_llm_prompt_context import (
    GetLLMPromptContextHandler,
    GetLLMPromptContextQuery,
)
from lykke.application.repositories import MessageRepositoryReadOnlyProtocol
from lykke.core.utils.dates import get_current_date
from lykke.core.utils.llm_snapshot import build_referenced_entities
from lykke.domain import value_objects
from lykke.domain.entities import MessageEntity, UserEntity
from lykke.domain.events.ai_chat_events import MessageSentEvent

if TYPE_CHECKING:
    from datetime import date as dt_date, datetime


NO_MODEL_REPLY = (
    "I can't answer yet: pick an AI model for me in Settings first, then try again."
)
FAILED_REPLY = "Something went wrong and I couldn't handle that. Please try again."


@dataclass(frozen=True)
class ProcessChatMessageCommand(Command):
    """Command to process a stored chat message message via LLM."""

    message_id: UUID


class ProcessChatMessageHandler(
    LLMHandlerMixin, BaseCommandHandler[ProcessChatMessageCommand, None]
):
    """Process a chat message into follow-up actions (reply, task, alarm, etc.)."""

    message_ro_repo: MessageRepositoryReadOnlyProtocol
    llm_gateway_factory: LLMGatewayFactoryProtocol
    get_llm_prompt_context_handler: GetLLMPromptContextHandler
    create_adhoc_task_handler: CreateAdhocTaskHandler
    record_task_action_handler: RecordTaskActionHandler
    add_alarm_to_day_handler: AddAlarmToDayHandler
    name = "process_chat_message"
    template_usecase = "process_chat_message"
    _inbound_message: MessageEntity | None = None
    _send_acknowledgment = True
    _has_replied = False

    async def handle(self, command: ProcessChatMessageCommand) -> None:
        """Run LLM processing for an inbound message and apply actions."""
        try:
            message = await self.message_ro_repo.get(command.message_id)
        except Exception:  # pylint: disable=broad-except
            logger.debug(f"Inbound message {command.message_id} not found")
            return

        # Only process inbound/user messages.
        if message.role != value_objects.MessageRole.USER:
            logger.debug(
                f"Skipping processing for message {message.id} role {message.role.value}",
            )
            return

        self._inbound_message = message
        if not self.user.settings.llm_provider:
            await self._send_reply(NO_MODEL_REPLY)
            return

        # Somebody is waiting for an answer, so a failure has to be visible to them.
        try:
            llm_run_result = await self.run_llm()
        except Exception:  # pylint: disable=broad-except
            logger.exception(f"Failed to answer message {message.id}")
            llm_run_result = None
        if llm_run_result is None:
            if not self._has_replied:
                await self._send_reply(FAILED_REPLY)
            return
        await self._record_llm_run_result(message_id=message.id, result=llm_run_result)

    async def _send_reply(self, content: str) -> None:
        """Save a reply; saving it is what delivers it to open apps."""
        body = content.strip()
        if not body or self._inbound_message is None:
            return
        reply = MessageEntity(
            user_id=self.user.id,
            role=value_objects.MessageRole.ASSISTANT,
            type=value_objects.MessageType.CHAT_OUTBOUND,
            content=body,
            meta={"in_reply_to_message_id": str(self._inbound_message.id)},
            triggered_by=self.name,
            date=get_current_date(self.user.settings.timezone),
        )
        reply.create()
        reply.add_event(
            MessageSentEvent(
                user_id=self.user.id,
                message_id=reply.id,
                role=reply.role.value,
                content_preview=reply.get_content_preview(),
            )
        )
        async with self.new_uow() as uow:
            uow.add(reply)
        self._has_replied = True

    async def build_prompt_input(self, date: dt_date) -> UseCasePromptInput:
        if self._inbound_message is None:
            raise RuntimeError("Inbound message context was not initialized")

        self._send_acknowledgment = await self._get_send_acknowledgment()
        prompt_context = await self.get_llm_prompt_context_handler.handle(
            GetLLMPromptContextQuery(date=date)
        )
        return UseCasePromptInput(
            prompt_context=prompt_context,
            extra_template_vars={
                "inbound_message": self._inbound_message,
                "send_acknowledgment": self._send_acknowledgment,
            },
        )

    def _build_llm_run_result_snapshot(
        self, result: LLMRunResult
    ) -> value_objects.LLMRunResultSnapshot:
        referenced_entities = build_referenced_entities(result.prompt_context)
        payload = result.request_payload or {}
        return value_objects.LLMRunResultSnapshot(
            current_time=result.current_time,
            llm_provider=result.llm_provider,
            system_prompt=result.system_prompt,
            referenced_entities=referenced_entities,
            messages=payload.get("request_messages"),
            tools=payload.get("request_tools"),
            tool_choice=payload.get("request_tool_choice"),
            model_params=payload.get("request_model_params"),
        )

    async def _record_llm_run_result(
        self, *, message_id: UUID, result: LLMRunResult
    ) -> None:
        snapshot = self._build_llm_run_result_snapshot(result)
        async with self.new_uow() as uow:
            try:
                message = await self.message_ro_repo.get(message_id)
            except Exception:  # pylint: disable=broad-except
                logger.debug(
                    f"Message {message_id} not found while recording llm_run_result"
                )
                return
            updated = message.update_llm_run_result(snapshot)
            if updated is message:
                return
            uow.add(updated)

    def build_tools(
        self,
        *,
        current_time: datetime,
        prompt_context: value_objects.LLMPromptContext,
        llm_provider: value_objects.LLMProvider,
    ) -> list[LLMTool]:
        if self._inbound_message is None:
            raise RuntimeError("Inbound message context was not initialized")

        inbound_message = self._inbound_message
        _ = current_time
        _ = llm_provider

        day_date = prompt_context.day.date

        async def _maybe_send_acknowledgment(message: str | None) -> None:
            if not self._send_acknowledgment:
                return
            if message is None or not message.strip():
                logger.debug(
                    f"Expected acknowledgment message for inbound message {inbound_message.id}",
                )
                return
            await self._send_reply(message)

        async def reply(message: str) -> None:
            """Reply to the user.

            Notes:
            - Use when you want to respond, or when no action is needed.
            """
            await self._send_reply(message)

        async def ask_question(message: str) -> None:
            """Ask the user a follow-up question.

            Notes:
            - Use when you need more information.
            """
            await self._send_reply(message)

        async def add_task(
            name: str,
            category: value_objects.TaskCategory,
            description: str | None = None,
            available_time: time | None = None,
            start_time: time | None = None,
            end_time: time | None = None,
            cutoff_time: time | None = None,
            tags: list[value_objects.TaskTag] | None = None,
            message: str | None = None,
        ) -> None:
            """Create a new task based on the message.

            Notes:
            - Use when the message contains a to-do or action.
            - category must be one of the TaskCategory enum values (UPPERCASE).
            - Time fields should be 24h format HH:MM.
            - Include an acknowledgment message when required.
            """
            time_window = None
            if any([available_time, start_time, end_time, cutoff_time]):
                time_window = value_objects.TimeWindow(
                    available_time=available_time,
                    start_time=start_time,
                    end_time=end_time,
                    cutoff_time=cutoff_time,
                )

            await self.create_adhoc_task_handler.handle(
                CreateAdhocTaskCommand(
                    scheduled_date=day_date,
                    name=name,
                    category=category,
                    description=description,
                    time_window=time_window,
                    tags=tags or [],
                )
            )
            await _maybe_send_acknowledgment(message)

        async def add_reminder(reminder: str, message: str | None = None) -> None:
            """Create a new reminder (task type REMINDER) based on the message.

            Notes:
            - Use for simple, quick reminders.
            - Include an acknowledgment message when required.
            """
            await self.create_adhoc_task_handler.handle(
                CreateAdhocTaskCommand(
                    scheduled_date=day_date,
                    name=reminder,
                    category=value_objects.TaskCategory.PLANNING,
                    type=value_objects.TaskType.REMINDER,
                )
            )
            await _maybe_send_acknowledgment(message)

        async def update_task(
            task_id: UUID,
            action: Literal["complete", "punt"],
            message: str | None = None,
        ) -> None:
            """Update an existing task when the message implies a status change.

            Notes:
            - Use only when the message refers to an existing task.
            - action must be "complete" or "punt".
            - Never invent task IDs; only use IDs shown in the context.
            - Include an acknowledgment message when required.
            """
            action_type = (
                value_objects.ActionType.COMPLETE
                if action == "complete"
                else value_objects.ActionType.PUNT
            )
            await self.record_task_action_handler.handle(
                RecordTaskActionCommand(
                    task_id=task_id,
                    action=value_objects.Action(
                        type=action_type, data={"source": "llm"}
                    ),
                )
            )
            await _maybe_send_acknowledgment(message)

        async def add_alarm(
            alarm_time: time,
            name: str | None = None,
            url: str = "",
            alarm_type: value_objects.AlarmType = value_objects.AlarmType.URL,
            message: str | None = None,
        ) -> None:
            """Add an alarm to today's day (user-local time).

            Notes:
            - Use when the user asks to set an alarm.
            - alarm_time should be 24h format HH:MM.
            - Include an acknowledgment message when required.
            """
            await self.add_alarm_to_day_handler.handle(
                AddAlarmToDayCommand(
                    date=day_date,
                    name=name,
                    time=alarm_time,
                    alarm_type=alarm_type,
                    url=url,
                )
            )
            await _maybe_send_acknowledgment(message)

        return [
            LLMTool(callback=reply),
            LLMTool(callback=ask_question),
            LLMTool(callback=add_task),
            LLMTool(callback=add_reminder),
            LLMTool(callback=add_alarm),
            LLMTool(callback=update_task),
        ]

    async def _get_send_acknowledgment(self) -> bool:
        configs = await self.usecase_config_ro_repo.search(
            value_objects.UseCaseConfigQuery(usecase=self.template_usecase)
        )
        if not configs:
            return True
        send_acknowledgment = configs[0].config.get("send_acknowledgment")
        if isinstance(send_acknowledgment, bool):
            return send_acknowledgment
        return True

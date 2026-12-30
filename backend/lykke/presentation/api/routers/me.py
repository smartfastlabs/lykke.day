"""Endpoints for retrieving the current authenticated user."""

import asyncio
from datetime import UTC, datetime as dt_datetime, time as dt_time
from typing import Annotated, Any
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect
from loguru import logger

from lykke.application.commands.brain_dump import (
    CreateBrainDumpCommand,
    CreateBrainDumpHandler,
    DeleteBrainDumpCommand,
    DeleteBrainDumpHandler,
    UpdateBrainDumpStatusCommand,
    UpdateBrainDumpStatusHandler,
)
from lykke.application.commands.auth import AuthenticatedDevice
from lykke.application.commands.day import (
    AddAlarmToDayCommand,
    AddAlarmToDayHandler,
    AddRoutineDefinitionToDayCommand,
    AddRoutineDefinitionToDayHandler,
    RemoveAlarmFromDayCommand,
    RemoveAlarmFromDayHandler,
    RescheduleDayCommand,
    RescheduleDayHandler,
    ScheduleDayCommand,
    ScheduleDayHandler,
    UpdateAlarmStatusCommand,
    UpdateAlarmStatusHandler,
)
from lykke.application.commands.message import (
    ReceiveChatMessageCommand,
    ReceiveChatMessageHandler,
)
from lykke.application.commands.user import UpdateUserCommand, UpdateUserHandler
from lykke.application.gateways.pubsub_protocol import PubSubGatewayProtocol
from lykke.application.llm import render_general_system_prompt
from lykke.application.queries import GetDayContextHandler, GetDayContextQuery
from lykke.application.queries.auth import GetDeviceHandler
from lykke.application.queries.list_base_personalities import (
    ListBasePersonalitiesHandler,
    ListBasePersonalitiesQuery,
)
from lykke.core.exceptions import NotFoundError
from lykke.core.utils.dates import (
    get_current_date,
    get_current_datetime_in_timezone,
    get_tomorrows_date,
)
from lykke.domain import value_objects
from lykke.domain.entities import UserEntity
from lykke.domain.value_objects import UserUpdateObject
from lykke.presentation.api.schemas import (
    AlarmSchema,
    BasePersonalitySchema,
    BrainDumpSchema,
    CalendarEntrySchema,
    DaySchema,
    RoutineSchema,
    SystemPromptPreviewSchema,
    TaskSchema,
    UserSchema,
    UserUpdateSchema,
)
from lykke.presentation.api.schemas.admin import DomainEventSchema
from lykke.presentation.api.schemas.message import (
    MessageSchema,
    SendMessageRequestSchema,
)
from lykke.presentation.api.schemas.mappers import (
    map_alarm_to_schema,
    map_brain_dump_to_schema,
    map_calendar_entry_to_schema,
    map_day_to_schema,
    map_message_to_schema,
    map_routine_to_schema,
    map_task_to_schema,
    map_user_to_schema,
)
from .dependencies.factories import (
    create_command_handler,
    create_query_handler,
    create_query_handler_websocket,
)
from .dependencies.services import get_pubsub_gateway
from .dependencies.user import (
    authenticate_device,
    close_when_signed_out,
    get_current_user,
)

router = APIRouter()


def _build_domain_event_payload(message: dict[str, Any]) -> DomainEventSchema | None:
    event_type = message.get("event_type")
    event_data = message.get("event_data")
    if not isinstance(event_type, str) or not isinstance(event_data, dict):
        return None

    stored_at = message.get("stored_at")
    if isinstance(stored_at, str):
        try:
            stored_at = dt_datetime.fromisoformat(stored_at)
        except ValueError:
            stored_at = None
    if not isinstance(stored_at, dt_datetime):
        stored_at = dt_datetime.now(UTC)

    event_id = message.get("id")
    if not isinstance(event_id, str):
        event_id = str(uuid4())

    return DomainEventSchema(
        id=event_id,
        event_type=event_type,
        event_data=event_data,
        stored_at=stored_at,
    )


@router.get("", response_model=UserSchema)
async def get_current_user_profile(
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> UserSchema:
    """Return the currently authenticated user."""
    return map_user_to_schema(user)


@router.websocket("/admin/domain-events")
async def domain_events_stream(
    websocket: WebSocket,
    device: Annotated[AuthenticatedDevice, Depends(authenticate_device)],
    pubsub_gateway: Annotated[PubSubGatewayProtocol, Depends(get_pubsub_gateway)],
    device_handler: Annotated[
        GetDeviceHandler, Depends(create_query_handler_websocket(GetDeviceHandler))
    ],
) -> None:
    """WebSocket endpoint for real-time domain events for the current user."""
    await websocket.accept()
    signed_out = asyncio.create_task(
        close_when_signed_out(websocket, device.session_id, device_handler)
    )
    try:
        async with pubsub_gateway.subscribe_to_user_channel(
            user_id=device.user.id, channel_type="domain-events"
        ) as subscription:
            while not signed_out.done():
                payload = await subscription.get_message(timeout=1.0)
                if payload and not signed_out.done():
                    event_payload = _build_domain_event_payload(payload)
                    if event_payload is None:
                        continue
                    await websocket.send_json(
                        {
                            "type": "domain_event",
                            "data": event_payload.model_dump(mode="json"),
                        }
                    )
    except WebSocketDisconnect:
        logger.info(f"Domain events WebSocket disconnected for user {device.user.id}")
    except Exception as exc:
        logger.error(f"Domain events WebSocket error: {exc}")
        try:
            await websocket.send_json(
                {"type": "error", "message": "An unexpected error occurred"}
            )
            await websocket.close()
        except Exception:
            pass
    finally:
        signed_out.cancel()


@router.put("", response_model=UserSchema)
async def update_current_user_profile(
    update_data: UserUpdateSchema,
    user: Annotated[UserEntity, Depends(get_current_user)],
    handler: Annotated[UpdateUserHandler, Depends(create_command_handler(UpdateUserHandler))],
) -> UserSchema:
    """Update the current authenticated user."""
    settings_update = None
    if update_data.settings is not None:
        provided_settings = update_data.settings.model_dump(exclude_unset=True)
        settings_update = value_objects.UserSettingUpdate.from_dict(provided_settings)

    update_object = UserUpdateObject(
        name=update_data.name,
        settings_update=settings_update,
    )
    updated_user = await handler.handle(
        UpdateUserCommand(update_data=update_object)
    )
    return map_user_to_schema(updated_user)


@router.get("/base-personalities", response_model=list[BasePersonalitySchema])
async def list_base_personalities(
    handler: Annotated[ListBasePersonalitiesHandler, Depends(create_query_handler(ListBasePersonalitiesHandler))],
) -> list[BasePersonalitySchema]:
    """List available base personalities."""
    personalities = await handler.handle(ListBasePersonalitiesQuery())
    return [
        BasePersonalitySchema.model_validate(personality)
        for personality in personalities
    ]


@router.get("/llm/system-prompt-preview", response_model=SystemPromptPreviewSchema)
async def get_general_llm_system_prompt_preview(
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> SystemPromptPreviewSchema:
    """Return the general LLM system prompt preview."""
    return SystemPromptPreviewSchema(
        rendered_prompt=render_general_system_prompt(user=user)
    )


# ============================================================================
# Tomorrow Context (Non-streaming)
# ============================================================================


async def _get_or_schedule_tomorrow_context(
    *,
    get_context_handler: GetDayContextHandler,
    schedule_handler: ScheduleDayHandler,
    user_timezone: str | None,
) -> value_objects.DayContext:
    tomorrow = get_tomorrows_date(user_timezone)
    try:
        return await get_context_handler.handle(GetDayContextQuery(date=tomorrow))
    except NotFoundError:
        return await schedule_handler.handle(ScheduleDayCommand(date=tomorrow))


async def _get_tomorrow_context(
    *,
    get_context_handler: GetDayContextHandler,
    user_timezone: str | None,
) -> value_objects.DayContext:
    """Get tomorrow's context, requiring it to already exist."""
    tomorrow = get_tomorrows_date(user_timezone)
    return await get_context_handler.handle(GetDayContextQuery(date=tomorrow))


@router.post("/tomorrow/ensure-scheduled", response_model=DaySchema)
async def ensure_tomorrow_scheduled(
    get_context_handler: Annotated[GetDayContextHandler, Depends(create_query_handler(GetDayContextHandler))],
    schedule_handler: Annotated[ScheduleDayHandler, Depends(create_command_handler(ScheduleDayHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> DaySchema:
    """Ensure tomorrow exists and is scheduled. Returns the Day."""
    context = await _get_or_schedule_tomorrow_context(
        get_context_handler=get_context_handler,
        schedule_handler=schedule_handler,
        user_timezone=user.settings.timezone,
    )
    return map_day_to_schema(context.day)


@router.put("/tomorrow/reschedule", response_model=DaySchema)
async def reschedule_tomorrow(
    handler: Annotated[RescheduleDayHandler, Depends(create_command_handler(RescheduleDayHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> DaySchema:
    """Reschedule tomorrow by cleaning up and recreating all non-adhoc tasks."""
    tomorrow = get_tomorrows_date(user.settings.timezone)
    context = await handler.handle(RescheduleDayCommand(date=tomorrow))
    return map_day_to_schema(context.day)


@router.get("/tomorrow/day", response_model=DaySchema)
async def get_tomorrow_day(
    get_context_handler: Annotated[GetDayContextHandler, Depends(create_query_handler(GetDayContextHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> DaySchema:
    """Get tomorrow's Day (requires it to be scheduled)."""
    context = await _get_tomorrow_context(
        get_context_handler=get_context_handler,
        user_timezone=user.settings.timezone,
    )
    return map_day_to_schema(context.day)


@router.get("/tomorrow/calendar-entries", response_model=list[CalendarEntrySchema])
async def get_tomorrow_calendar_entries(
    get_context_handler: Annotated[GetDayContextHandler, Depends(create_query_handler(GetDayContextHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> list[CalendarEntrySchema]:
    """Get tomorrow's calendar entries (requires it to be scheduled)."""
    context = await _get_tomorrow_context(
        get_context_handler=get_context_handler,
        user_timezone=user.settings.timezone,
    )
    return [
        map_calendar_entry_to_schema(entry, user_timezone=user.settings.timezone)
        for entry in context.calendar_entries
    ]


@router.get("/tomorrow/tasks", response_model=list[TaskSchema])
async def get_tomorrow_tasks(
    get_context_handler: Annotated[GetDayContextHandler, Depends(create_query_handler(GetDayContextHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> list[TaskSchema]:
    """Get tomorrow's tasks (requires it to be scheduled)."""
    context = await _get_tomorrow_context(
        get_context_handler=get_context_handler,
        user_timezone=user.settings.timezone,
    )
    current_time = get_current_datetime_in_timezone(user.settings.timezone)
    return [
        map_task_to_schema(
            task, current_time=current_time, user_timezone=user.settings.timezone
        )
        for task in context.tasks
    ]


@router.get("/tomorrow/routines", response_model=list[RoutineSchema])
async def get_tomorrow_routines(
    get_context_handler: Annotated[GetDayContextHandler, Depends(create_query_handler(GetDayContextHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> list[RoutineSchema]:
    """Get tomorrow's routines (requires it to be scheduled)."""
    context = await _get_tomorrow_context(
        get_context_handler=get_context_handler,
        user_timezone=user.settings.timezone,
    )
    current_time = get_current_datetime_in_timezone(user.settings.timezone)
    return [
        map_routine_to_schema(
            routine,
            tasks=context.tasks,
            current_time=current_time,
            user_timezone=user.settings.timezone,
        )
        for routine in context.routines
    ]


# ============================================================================
# Today's Alarms
# ============================================================================


@router.post("/today/alarms", response_model=AlarmSchema)
async def add_alarm_to_today(
    time: dt_time,
    handler: Annotated[AddAlarmToDayHandler, Depends(create_command_handler(AddAlarmToDayHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
    name: str | None = None,
    alarm_type: value_objects.AlarmType = value_objects.AlarmType.URL,
    url: str = "",
) -> AlarmSchema:
    """Add an alarm to today."""
    date = get_current_date(user.settings.timezone)
    alarm = await handler.handle(
        AddAlarmToDayCommand(
            date=date,
            name=name,
            time=time,
            alarm_type=alarm_type,
            url=url,
        )
    )
    return map_alarm_to_schema(alarm)


# ============================================================================
# Tomorrow's Alarms
# ============================================================================


@router.post("/tomorrow/alarms", response_model=AlarmSchema)
async def add_alarm_to_tomorrow(
    time: dt_time,
    handler: Annotated[AddAlarmToDayHandler, Depends(create_command_handler(AddAlarmToDayHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
    name: str | None = None,
    alarm_type: value_objects.AlarmType = value_objects.AlarmType.URL,
    url: str = "",
) -> AlarmSchema:
    """Add an alarm to tomorrow."""
    date = get_tomorrows_date(user.settings.timezone)
    alarm = await handler.handle(
        AddAlarmToDayCommand(
            date=date,
            name=name,
            time=time,
            alarm_type=alarm_type,
            url=url,
        )
    )
    return map_alarm_to_schema(alarm)


@router.delete("/tomorrow/alarms", response_model=AlarmSchema)
async def remove_alarm_from_tomorrow(
    name: str,
    time: dt_time,
    handler: Annotated[RemoveAlarmFromDayHandler, Depends(create_command_handler(RemoveAlarmFromDayHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
    alarm_type: value_objects.AlarmType | None = None,
    url: str | None = None,
) -> AlarmSchema:
    """Remove an alarm from tomorrow."""
    date = get_tomorrows_date(user.settings.timezone)
    alarm = await handler.handle(
        RemoveAlarmFromDayCommand(
            date=date,
            name=name,
            time=time,
            alarm_type=alarm_type,
            url=url,
        )
    )
    return map_alarm_to_schema(alarm)


@router.patch("/tomorrow/alarms/{alarm_id}", response_model=AlarmSchema)
async def update_alarm_status_for_tomorrow(
    alarm_id: UUID,
    status: value_objects.AlarmStatus,
    handler: Annotated[UpdateAlarmStatusHandler, Depends(create_command_handler(UpdateAlarmStatusHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
    snoozed_until: dt_datetime | None = None,
) -> AlarmSchema:
    """Update an alarm's status for tomorrow."""
    date = get_tomorrows_date(user.settings.timezone)
    alarm = await handler.handle(
        UpdateAlarmStatusCommand(
            date=date,
            alarm_id=alarm_id,
            status=status,
            snoozed_until=snoozed_until,
        )
    )
    return map_alarm_to_schema(alarm)


@router.delete("/today/alarms", response_model=AlarmSchema)
async def remove_alarm_from_today(
    name: str,
    time: dt_time,
    handler: Annotated[RemoveAlarmFromDayHandler, Depends(create_command_handler(RemoveAlarmFromDayHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
    alarm_type: value_objects.AlarmType | None = None,
    url: str | None = None,
) -> AlarmSchema:
    """Remove an alarm from today."""
    date = get_current_date(user.settings.timezone)
    alarm = await handler.handle(
        RemoveAlarmFromDayCommand(
            date=date,
            name=name,
            time=time,
            alarm_type=alarm_type,
            url=url,
        )
    )
    return map_alarm_to_schema(alarm)


@router.patch("/today/alarms/{alarm_id}", response_model=AlarmSchema)
async def update_alarm_status_for_today(
    alarm_id: UUID,
    status: value_objects.AlarmStatus,
    handler: Annotated[UpdateAlarmStatusHandler, Depends(create_command_handler(UpdateAlarmStatusHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
    snoozed_until: dt_datetime | None = None,
) -> AlarmSchema:
    """Update an alarm's status for today."""
    date = get_current_date(user.settings.timezone)
    alarm = await handler.handle(
        UpdateAlarmStatusCommand(
            date=date,
            alarm_id=alarm_id,
            status=status,
            snoozed_until=snoozed_until,
        )
    )
    return map_alarm_to_schema(alarm)


# ============================================================================
# Today's Brain Dump
# ============================================================================


@router.post("/today/brain-dump", response_model=BrainDumpSchema)
async def add_brain_dump_to_today(
    text: str,
    handler: Annotated[CreateBrainDumpHandler, Depends(create_command_handler(CreateBrainDumpHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> BrainDumpSchema:
    """Add a brain dump to today."""
    date = get_current_date(user.settings.timezone)
    item = await handler.handle(CreateBrainDumpCommand(date=date, text=text))
    return map_brain_dump_to_schema(item)


@router.patch("/today/brain-dump/{item_id}", response_model=BrainDumpSchema)
async def update_brain_dump_status(
    item_id: UUID,
    status: value_objects.BrainDumpStatus,
    handler: Annotated[UpdateBrainDumpStatusHandler, Depends(create_command_handler(UpdateBrainDumpStatusHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> BrainDumpSchema:
    """Update a brain dump's status for today."""
    date = get_current_date(user.settings.timezone)
    item = await handler.handle(
        UpdateBrainDumpStatusCommand(date=date, item_id=item_id, status=status)
    )
    return map_brain_dump_to_schema(item)


@router.delete("/today/brain-dump/{item_id}", response_model=BrainDumpSchema)
async def remove_brain_dump_from_today(
    item_id: UUID,
    handler: Annotated[DeleteBrainDumpHandler, Depends(create_command_handler(DeleteBrainDumpHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> BrainDumpSchema:
    """Remove a brain dump from today."""
    date = get_current_date(user.settings.timezone)
    item = await handler.handle(DeleteBrainDumpCommand(date=date, item_id=item_id))
    return map_brain_dump_to_schema(item)


# ============================================================================
# Chat
# ============================================================================


@router.post("/messages", response_model=MessageSchema, status_code=201)
async def send_message(
    data: SendMessageRequestSchema,
    handler: Annotated[
        ReceiveChatMessageHandler,
        Depends(create_command_handler(ReceiveChatMessageHandler)),
    ],
) -> MessageSchema:
    """Send the assistant a message. Its reply arrives through live updates."""
    message = await handler.handle(ReceiveChatMessageCommand(content=data.content))
    return map_message_to_schema(message)


# ============================================================================
# Today's Routines
# ============================================================================


@router.post("/today/routines", response_model=list[TaskSchema])
async def add_routine_to_today(
    routine_definition_id: UUID,
    handler: Annotated[AddRoutineDefinitionToDayHandler, Depends(create_command_handler(AddRoutineDefinitionToDayHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> list[TaskSchema]:
    """Add a routine's tasks to today (creates today's routine if needed)."""
    date = get_current_date(user.settings.timezone)
    tasks = await handler.handle(
        AddRoutineDefinitionToDayCommand(
            date=date,
            routine_definition_id=routine_definition_id,
        )
    )
    return [map_task_to_schema(task) for task in tasks]


@router.post("/tomorrow/routines", response_model=list[TaskSchema])
async def add_routine_to_tomorrow(
    routine_definition_id: UUID,
    handler: Annotated[AddRoutineDefinitionToDayHandler, Depends(create_command_handler(AddRoutineDefinitionToDayHandler))],
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> list[TaskSchema]:
    """Add a routine's tasks to tomorrow (creates tomorrow's routine if needed)."""
    date = get_tomorrows_date(user.settings.timezone)
    tasks = await handler.handle(
        AddRoutineDefinitionToDayCommand(
            date=date,
            routine_definition_id=routine_definition_id,
        )
    )
    return [map_task_to_schema(task) for task in tasks]

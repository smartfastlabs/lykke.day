"""Router for Calendar CRUD operations."""

from collections.abc import AsyncIterator
from datetime import timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException

from lykke.application.commands.calendar import (
    DeleteCalendarCommand,
    DeleteCalendarHandler,
    SyncAllCalendarsCommand,
    SyncAllCalendarsHandler,
    SyncCalendarCommand,
    SyncCalendarHandler,
    UpdateCalendarCommand,
    UpdateCalendarHandler,
)
from lykke.application.queries.calendar import (
    GetCalendarHandler,
    GetCalendarQuery,
    SearchCalendarsHandler,
    SearchCalendarsQuery,
)
from lykke.domain import value_objects
from lykke.domain.entities import UserEntity
from lykke.domain.value_objects import CalendarUpdateObject
from lykke.infrastructure.calendar_sync_lock import calendar_sync_lock
from lykke.presentation.api.schemas import (
    CalendarSchema,
    CalendarUpdateSchema,
    PagedResponseSchema,
    QuerySchema,
    SyncCalendarsRequestSchema,
)
from lykke.presentation.api.schemas.mappers import map_calendar_to_schema
from lykke.presentation.workers.tasks.calendar import sync_calendars_task

from .dependencies.factories import create_command_handler, create_query_handler
from .dependencies.user import get_current_user
from .utils import build_search_query, create_paged_response

router = APIRouter()


@router.get("/{uuid}", response_model=CalendarSchema)
async def get_calendar(
    uuid: UUID,
    handler: Annotated[GetCalendarHandler, Depends(create_query_handler(GetCalendarHandler))],
) -> CalendarSchema:
    """Get a single calendar by ID."""
    calendar = await handler.handle(GetCalendarQuery(calendar_id=uuid))
    return map_calendar_to_schema(calendar)


async def _wait_for_running_sync(
    user: Annotated[UserEntity, Depends(get_current_user)],
) -> AsyncIterator[None]:
    async with calendar_sync_lock(user.id, wait_seconds=60) as acquired:
        if not acquired:
            raise HTTPException(409, "Your calendars are still syncing. Try again soon.")
        yield


@router.post("/opened", status_code=202)
async def app_opened(user: Annotated[UserEntity, Depends(get_current_user)]) -> None:
    """Freshen calendars in the background because somebody is looking at the app."""
    await sync_calendars_task.kiq(user_id=user.id, only_if_stale=True)


@router.post(
    "/sync",
    response_model=list[CalendarSchema],
    dependencies=[Depends(_wait_for_running_sync)],
)
async def sync_calendars(
    data: SyncCalendarsRequestSchema,
    handler: Annotated[SyncAllCalendarsHandler, Depends(create_command_handler(SyncAllCalendarsHandler))],
) -> list[CalendarSchema]:
    """Sync every calendar that is switched on, now."""
    calendars = await handler.handle(
        SyncAllCalendarsCommand(max_age=timedelta(0), full=data.full)
    )
    return [map_calendar_to_schema(calendar) for calendar in calendars]


@router.post(
    "/{uuid}/sync",
    response_model=CalendarSchema,
    dependencies=[Depends(_wait_for_running_sync)],
)
async def sync_calendar(
    uuid: UUID,
    data: SyncCalendarsRequestSchema,
    handler: Annotated[SyncCalendarHandler, Depends(create_command_handler(SyncCalendarHandler))],
) -> CalendarSchema:
    """Sync one calendar now."""
    calendar = await handler.handle(
        SyncCalendarCommand(calendar_id=uuid, full=data.full)
    )
    return map_calendar_to_schema(calendar)


@router.post("/", response_model=PagedResponseSchema[CalendarSchema])
async def search_calendars(
    handler: Annotated[SearchCalendarsHandler, Depends(create_query_handler(SearchCalendarsHandler))],
    query: QuerySchema[value_objects.CalendarQuery],
) -> PagedResponseSchema[CalendarSchema]:
    """Search calendars with pagination and optional filters."""
    search_query = build_search_query(query, value_objects.CalendarQuery)
    result = await handler.handle(
        SearchCalendarsQuery(search_query=search_query)
    )
    return create_paged_response(result, map_calendar_to_schema)


@router.put("/{uuid}", response_model=CalendarSchema)
async def update_calendar(
    uuid: UUID,
    update_data: CalendarUpdateSchema,
    handler: Annotated[UpdateCalendarHandler, Depends(create_command_handler(UpdateCalendarHandler))],
) -> CalendarSchema:
    """Update a calendar."""
    # Convert schema to update object
    update_object = CalendarUpdateObject(
        name=update_data.name,
        auth_token_id=update_data.auth_token_id,
        default_event_category=update_data.default_event_category,
        sync_enabled=update_data.sync_enabled,
    )
    updated = await handler.handle(
        UpdateCalendarCommand(calendar_id=uuid, update_data=update_object)
    )
    return map_calendar_to_schema(updated)


@router.delete("/{uuid}", status_code=200)
async def delete_calendar(
    uuid: UUID,
    handler: Annotated[DeleteCalendarHandler, Depends(create_command_handler(DeleteCalendarHandler))],
) -> None:
    """Delete a calendar."""
    await handler.handle(DeleteCalendarCommand(calendar_id=uuid))

"""Router for Calendar CRUD operations."""

from datetime import timedelta
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, status

from lykke.application.background import BackgroundProtocol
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
from lykke.core.constants import CALENDAR_STALE_AFTER
from lykke.domain import value_objects
from lykke.domain.value_objects import CalendarUpdateObject
from lykke.presentation.api.schemas import (
    CalendarSchema,
    CalendarUpdateSchema,
    PagedResponseSchema,
    QuerySchema,
    SyncCalendarsRequestSchema,
)
from lykke.presentation.api.schemas.mappers import map_calendar_to_schema

from .dependencies.factories import create_command_handler, create_query_handler
from .dependencies.services import get_background
from .utils import build_search_query, create_paged_response, get_cleared_fields

router = APIRouter()

# How long somebody waits for a background sync to finish before theirs can start.
_SYNC_WAIT_SECONDS = 60


@router.get("/{uuid}", response_model=CalendarSchema)
async def get_calendar(
    uuid: UUID,
    handler: Annotated[
        GetCalendarHandler, Depends(create_query_handler(GetCalendarHandler))
    ],
) -> CalendarSchema:
    """Get a single calendar by ID."""
    calendar = await handler.handle(GetCalendarQuery(calendar_id=uuid))
    return map_calendar_to_schema(calendar)


@router.post("/opened", status_code=202)
async def app_opened(
    background: Annotated[BackgroundProtocol, Depends(get_background)],
) -> None:
    """Freshen calendars in the background because somebody is looking at the app."""
    background.start(SyncAllCalendarsCommand(max_age=CALENDAR_STALE_AFTER))


@router.post("/sync", response_model=list[CalendarSchema])
async def sync_calendars(
    data: SyncCalendarsRequestSchema,
    handler: Annotated[
        SyncAllCalendarsHandler,
        Depends(create_command_handler(SyncAllCalendarsHandler)),
    ],
) -> list[CalendarSchema]:
    """Sync every calendar that is switched on, now."""
    calendars = await handler.handle(
        SyncAllCalendarsCommand(
            max_age=timedelta(0), full=data.full, wait_seconds=_SYNC_WAIT_SECONDS
        )
    )
    return [map_calendar_to_schema(calendar) for calendar in calendars]


@router.post("/{uuid}/sync", response_model=CalendarSchema)
async def sync_calendar(
    uuid: UUID,
    data: SyncCalendarsRequestSchema,
    handler: Annotated[
        SyncCalendarHandler, Depends(create_command_handler(SyncCalendarHandler))
    ],
) -> CalendarSchema:
    """Sync one calendar now."""
    calendar = await handler.handle(
        SyncCalendarCommand(
            calendar_id=uuid, full=data.full, wait_seconds=_SYNC_WAIT_SECONDS
        )
    )
    return map_calendar_to_schema(calendar)


@router.post("/", response_model=PagedResponseSchema[CalendarSchema])
async def search_calendars(
    handler: Annotated[
        SearchCalendarsHandler, Depends(create_query_handler(SearchCalendarsHandler))
    ],
    query: QuerySchema[value_objects.CalendarQuery],
) -> PagedResponseSchema[CalendarSchema]:
    """Search calendars with pagination and optional filters."""
    search_query = build_search_query(query, value_objects.CalendarQuery)
    result = await handler.handle(SearchCalendarsQuery(search_query=search_query))
    return create_paged_response(result, map_calendar_to_schema)


@router.put("/{uuid}", response_model=CalendarSchema)
async def update_calendar(
    uuid: UUID,
    update_data: CalendarUpdateSchema,
    handler: Annotated[
        UpdateCalendarHandler, Depends(create_command_handler(UpdateCalendarHandler))
    ],
) -> CalendarSchema:
    """Update a calendar."""
    # Convert schema to update object
    update_object = CalendarUpdateObject(
        name=update_data.name,
        default_event_category=update_data.default_event_category,
        sync_enabled=update_data.sync_enabled,
        cleared=get_cleared_fields(update_data, CalendarUpdateObject),
    )
    updated = await handler.handle(
        UpdateCalendarCommand(calendar_id=uuid, update_data=update_object)
    )
    return map_calendar_to_schema(updated)


@router.delete("/{uuid}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_calendar(
    uuid: UUID,
    handler: Annotated[
        DeleteCalendarHandler, Depends(create_command_handler(DeleteCalendarHandler))
    ],
) -> None:
    """Delete a calendar."""
    await handler.handle(DeleteCalendarCommand(calendar_id=uuid))

"""Router for Calendar Entry operations."""

from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from lykke.application.commands.calendar_entry import (
    CreateCalendarEntryCommand,
    CreateCalendarEntryHandler,
    DeleteCalendarEntryCommand,
    DeleteCalendarEntryHandler,
    UpdateCalendarEntryCommand,
    UpdateCalendarEntryHandler,
)
from lykke.domain import value_objects
from lykke.presentation.api.schemas import (
    CalendarEntryCreateSchema,
    CalendarEntrySchema,
    CalendarEntryUpdateSchema,
)
from lykke.presentation.api.schemas.mappers import map_calendar_entry_to_schema

from .dependencies.factories import create_command_handler
from .dependencies.services import get_current_user_settings
from .utils import get_cleared_fields

router = APIRouter()


@router.post("/", response_model=CalendarEntrySchema, status_code=201)
async def create_calendar_entry(
    data: CalendarEntryCreateSchema,
    user_settings: Annotated[value_objects.UserSettings, Depends(get_current_user_settings)],
    handler: Annotated[
        CreateCalendarEntryHandler,
        Depends(create_command_handler(CreateCalendarEntryHandler)),
    ],
) -> CalendarEntrySchema:
    """Create a first-party (Lykke) calendar entry. Timed events only."""
    entry = await handler.handle(
        CreateCalendarEntryCommand(
            name=data.name,
            starts_at=data.starts_at,
            ends_at=data.ends_at,
            category=data.category,
        )
    )
    return map_calendar_entry_to_schema(
        entry, day_clock=user_settings.day_clock
    )


@router.delete("/{uuid}", status_code=204)
async def delete_calendar_entry(
    uuid: UUID,
    handler: Annotated[
        DeleteCalendarEntryHandler,
        Depends(create_command_handler(DeleteCalendarEntryHandler)),
    ],
) -> None:
    """Delete a calendar entry."""
    await handler.handle(DeleteCalendarEntryCommand(calendar_entry_id=uuid))


@router.put("/{uuid}", response_model=CalendarEntrySchema)
async def update_calendar_entry(
    uuid: UUID,
    update_data: CalendarEntryUpdateSchema,
    handler: Annotated[
        UpdateCalendarEntryHandler,
        Depends(create_command_handler(UpdateCalendarEntryHandler)),
    ],
    user_settings: Annotated[value_objects.UserSettings, Depends(get_current_user_settings)],
) -> CalendarEntrySchema:
    """Update a calendar entry."""
    update_object = value_objects.CalendarEntryUpdateObject(
        name=update_data.name,
        status=update_data.status,
        attendance_status=update_data.attendance_status,
        starts_at=update_data.starts_at,
        ends_at=update_data.ends_at,
        frequency=update_data.frequency,
        category=update_data.category,
        calendar_entry_series_id=update_data.calendar_entry_series_id,
        cleared=get_cleared_fields(update_data, value_objects.CalendarEntryUpdateObject),
    )
    updated = await handler.handle(
        UpdateCalendarEntryCommand(calendar_entry_id=uuid, update_data=update_object)
    )
    return map_calendar_entry_to_schema(updated, day_clock=user_settings.day_clock)

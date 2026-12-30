"""Endpoints for the settings."""

from typing import Annotated

from fastapi import APIRouter, Depends

from lykke.application.commands.settings import (
    UpdateSettingsCommand,
    UpdateSettingsHandler,
)
from lykke.domain.value_objects import Settings, SettingsUpdate
from lykke.presentation.api.schemas import SettingsSchema, SettingsUpdateSchema
from lykke.presentation.api.schemas.mappers import map_settings_to_schema

from .dependencies.factories import create_command_handler
from .dependencies.services import get_current_settings

router = APIRouter()


@router.get("", response_model=SettingsSchema)
async def get_settings(
    settings: Annotated[Settings, Depends(get_current_settings)],
) -> SettingsSchema:
    """Get the settings."""
    return map_settings_to_schema(settings)


@router.put("", response_model=SettingsSchema)
async def update_settings(
    update_data: SettingsUpdateSchema,
    handler: Annotated[
        UpdateSettingsHandler, Depends(create_command_handler(UpdateSettingsHandler))
    ],
) -> SettingsSchema:
    """Change the settings that are in the request, and leave the rest alone."""
    updated = await handler.handle(
        UpdateSettingsCommand(
            update=SettingsUpdate.from_dict(update_data.model_dump(exclude_unset=True))
        )
    )
    return map_settings_to_schema(updated)

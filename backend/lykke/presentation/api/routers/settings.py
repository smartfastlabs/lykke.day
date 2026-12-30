"""Endpoints for the settings."""

from typing import Annotated

from fastapi import APIRouter, Depends

from lykke.application.commands.settings import (
    UpdateUserSettingsCommand,
    UpdateUserSettingsHandler,
)
from lykke.domain.value_objects import UserSettings, UserSettingsUpdate
from lykke.presentation.api.schemas import SettingsSchema, SettingsUpdateSchema
from lykke.presentation.api.schemas.mappers import map_settings_to_schema

from .dependencies.factories import create_command_handler
from .dependencies.services import get_current_user_settings

router = APIRouter()


@router.get("", response_model=SettingsSchema)
async def get_settings(
    user_settings: Annotated[UserSettings, Depends(get_current_user_settings)],
) -> SettingsSchema:
    """Get the settings."""
    return map_settings_to_schema(user_settings)


@router.put("", response_model=SettingsSchema)
async def update_settings(
    update_data: SettingsUpdateSchema,
    handler: Annotated[
        UpdateUserSettingsHandler,
        Depends(create_command_handler(UpdateUserSettingsHandler)),
    ],
) -> SettingsSchema:
    """Change the settings that are in the request, and leave the rest alone."""
    updated = await handler.handle(
        UpdateUserSettingsCommand(
            update=UserSettingsUpdate.from_dict(
                update_data.model_dump(exclude_unset=True)
            )
        )
    )
    return map_settings_to_schema(updated)

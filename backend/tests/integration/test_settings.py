"""Changing the settings."""

import pytest

from lykke.application.commands.settings import (
    UpdateSettingsCommand,
    UpdateSettingsHandler,
)
from lykke.domain.value_objects import (
    AlarmPreset,
    LLMProvider,
    Settings,
    SettingsUpdate,
)
from lykke.infrastructure.repositories import SettingsRepository


@pytest.mark.asyncio
async def test_everything_survives_saving() -> None:
    assert await SettingsRepository().get() == Settings()

    settings = Settings(
        name="Sam",
        llm_provider=LLMProvider.ANTHROPIC,
        timezone="America/Chicago",
        morning_overview_time="07:30",
        alarm_presets=[AlarmPreset(name="Wake up")],
    )
    settings = Settings.from_dict(settings.__dict__)
    await SettingsRepository().save(settings)

    assert await SettingsRepository().get() == settings


@pytest.mark.asyncio
async def test_an_update_builds_on_what_is_saved_now(handlers) -> None:
    # The handler's own copy is from before this.
    handler = handlers.create(UpdateSettingsHandler)
    await SettingsRepository().save(Settings(name="Sam"))

    updated = await handler.handle(
        UpdateSettingsCommand(update=SettingsUpdate.from_dict({"timezone": "UTC"}))
    )

    assert (updated.name, updated.timezone) == ("Sam", "UTC")
    assert await SettingsRepository().get() == updated


@pytest.mark.asyncio
async def test_settings_belong_to_the_unit_of_work(handlers) -> None:
    with pytest.raises(ValueError, match="No"):
        async with handlers.uow_factory.create() as uow:
            await uow.save_settings(Settings(name="Sam"))
            raise ValueError("No")

    assert (await SettingsRepository().get()).name is None

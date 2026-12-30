"""Settings schemas."""

from datetime import time

from pydantic import Field

from lykke.domain.value_objects import (
    CalendarEntryNotificationChannel,
    LLMProvider,
)
from lykke.domain.value_objects.settings import LATEST_DAY_START

from .alarm import AlarmPresetSchema
from .base import BaseSchema


class CalendarEntryNotificationRuleSchema(BaseSchema):
    """Schema for a single calendar entry notification rule."""

    channel: CalendarEntryNotificationChannel
    minutes_before: int = 0


class CalendarEntryNotificationSettingsSchema(BaseSchema):
    """Schema for calendar entry notification settings."""

    enabled: bool = True
    rules: list[CalendarEntryNotificationRuleSchema] = Field(default_factory=list)


class StatusSignalGoalSchema(BaseSchema):
    """Goal guidance for a user status signal."""

    text: str = ""
    value: float | None = None


class StatusSignalSchema(BaseSchema):
    """Schema for a user-defined status signal."""

    name: str
    slug: str
    description: str = ""
    goal: StatusSignalGoalSchema = Field(default_factory=StatusSignalGoalSchema)


class SettingsSchema(BaseSchema):
    """Schema for the settings."""

    name: str | None = None
    template_defaults: list[str]
    llm_provider: LLMProvider | None = None
    timezone: str | None = None
    day_starts_at: time  # HH:MM format in user's local timezone
    base_personality_slug: str = "default"
    llm_personality_amendments: list[str] = Field(default_factory=list)
    morning_overview_time: time | None = None  # HH:MM format in user's local timezone
    alarm_presets: list[AlarmPresetSchema] = Field(default_factory=list)
    calendar_entry_notification_settings: CalendarEntryNotificationSettingsSchema
    status_signals: list[StatusSignalSchema] = Field(default_factory=list)


class SettingsUpdateSchema(BaseSchema):
    """Schema for changing some of the settings."""

    name: str | None = None
    template_defaults: list[str] | None = Field(
        default=None, min_length=7, max_length=7
    )
    llm_provider: LLMProvider | None = None
    timezone: str | None = None
    day_starts_at: time | None = Field(default=None, le=LATEST_DAY_START)
    base_personality_slug: str | None = None
    llm_personality_amendments: list[str] | None = None
    morning_overview_time: time | None = None  # HH:MM format in user's local timezone
    alarm_presets: list[AlarmPresetSchema] | None = None
    calendar_entry_notification_settings: (
        CalendarEntryNotificationSettingsSchema | None
    ) = None
    status_signals: list[StatusSignalSchema] | None = None

"""Calendar schema."""

from datetime import datetime
from uuid import UUID

from lykke.domain.value_objects.sync import CalendarSyncError
from lykke.domain.value_objects.task import EventCategory

from .base import BaseEntitySchema, BaseSchema


class CalendarCreateSchema(BaseSchema):
    """API schema for creating a Calendar entity."""

    name: str
    auth_token_id: UUID | None = None
    platform_id: str
    platform: str
    default_event_category: EventCategory | None = None


class CalendarSchema(CalendarCreateSchema, BaseEntitySchema):
    """API schema for Calendar entity."""

    user_id: UUID
    sync_enabled: bool = False
    last_sync_at: datetime | None = None
    sync_error: CalendarSyncError | None = None


class CalendarUpdateSchema(BaseSchema):
    """API schema for Calendar update requests."""

    name: str | None = None
    auth_token_id: UUID | None = None
    default_event_category: EventCategory | None = None
    sync_enabled: bool | None = None


class SyncCalendarsRequestSchema(BaseSchema):
    """API schema for asking for a sync."""

    # Read everything again instead of only what changed.
    full: bool = False

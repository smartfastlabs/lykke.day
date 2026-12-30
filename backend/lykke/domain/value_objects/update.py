"""Update objects for entity updates."""

from __future__ import annotations

from dataclasses import dataclass, field, fields
from typing import TYPE_CHECKING, Any, ClassVar

from .base import BaseRequestObject

if TYPE_CHECKING:
    from datetime import date as dt_date, datetime, time
    from uuid import UUID

    from .ai_chat import FactoidCriticality, FactoidType
    from .day import Alarm, DayStatus, DayTag
    from .high_level_plan import HighLevelPlan
    from .routine_definition import (
        RecurrenceSchedule,
        RoutineDefinitionTask,
        TimeWindow,
    )
    from .task import (
        CalendarEntryAttendanceStatus,
        EventCategory,
        TaskCategory,
        TaskFrequency,
        TaskStatus,
        TaskType,
    )
    from .time_block import (
        DayTemplateTimeBlock,
        DayTimeBlock,
        TimeBlockCategory,
        TimeBlockType,
    )


@dataclass(kw_only=True)
class BaseUpdateObject(BaseRequestObject):
    """Base class for all update objects.

    Update objects contain optional fields for all updateable fields on an entity.
    Fields that should not be updated (like id, created_at, etc.) are
    excluded from update objects.

    None means that a field stays as it is. To empty one, name it in `cleared`.
    """

    # Fields that the entity can do without.
    CLEARABLE: ClassVar[frozenset[str]] = frozenset()

    cleared: list[str] = field(default_factory=list)

    def __post_init__(self) -> None:
        if required := set(self.cleared) - self.CLEARABLE:
            raise ValueError(f"These can't be empty: {', '.join(sorted(required))}")

    def changes(self) -> dict[str, Any]:
        """Get the new value of every field that changes."""
        changes = {
            field_info.name: value
            for field_info in fields(self)
            if field_info.name != "cleared"
            and (value := getattr(self, field_info.name)) is not None
        }
        return {**changes, **dict.fromkeys(self.cleared)}


@dataclass(kw_only=True)
class TaskDefinitionUpdateObject(BaseUpdateObject):
    """Update object for TaskDefinition entity."""

    name: str | None = None
    description: str | None = None
    type: TaskType | None = None


@dataclass(kw_only=True)
class TaskUpdateObject(BaseUpdateObject):
    """Update object for Task entity."""

    scheduled_date: dt_date | None = None
    status: TaskStatus | None = None
    snoozed_until: datetime | None = None


@dataclass(kw_only=True)
class TriggerUpdateObject(BaseUpdateObject):
    """Update object for Trigger entity."""

    name: str | None = None
    description: str | None = None


@dataclass(kw_only=True)
class TacticUpdateObject(BaseUpdateObject):
    """Update object for Tactic entity."""

    name: str | None = None
    description: str | None = None


@dataclass(kw_only=True)
class TimeBlockDefinitionUpdateObject(BaseUpdateObject):
    """Update object for TimeBlockDefinition entity."""

    name: str | None = None
    description: str | None = None
    type: TimeBlockType | None = None
    category: TimeBlockCategory | None = None


@dataclass(kw_only=True)
class RoutineDefinitionUpdateObject(BaseUpdateObject):
    """Update object for RoutineDefinition entity."""

    CLEARABLE = frozenset({"time_window"})

    name: str | None = None
    category: TaskCategory | None = None
    routine_definition_schedule: RecurrenceSchedule | None = None
    description: str | None = None
    time_window: TimeWindow | None = None
    tasks: list[RoutineDefinitionTask] | None = None


@dataclass(kw_only=True)
class RoutineDefinitionTaskUpdateObject(BaseUpdateObject):
    """Update object for a task in a RoutineDefinition."""

    CLEARABLE = frozenset({"name", "task_schedule", "time_window"})

    name: str | None = None
    task_schedule: RecurrenceSchedule | None = None
    time_window: TimeWindow | None = None


@dataclass(kw_only=True)
class AuthTokenUpdateObject(BaseUpdateObject):
    """Update object for AuthToken entity."""

    token: str | None = None
    refresh_token: str | None = None
    token_uri: str | None = None
    client_id: str | None = None
    client_secret: str | None = None
    scopes: list[Any] | None = None
    expires_at: datetime | None = None


@dataclass(kw_only=True)
class DeviceSessionUpdateObject(BaseUpdateObject):
    """Update object for DeviceSession entity."""

    name: str | None = None
    last_seen_at: datetime | None = None


@dataclass(kw_only=True)
class DayTemplateUpdateObject(BaseUpdateObject):
    """Update object for DayTemplate entity."""

    CLEARABLE = frozenset({"start_time", "end_time", "icon", "high_level_plan"})

    slug: str | None = None
    start_time: time | None = None
    end_time: time | None = None
    icon: str | None = None
    routine_definition_ids: list[UUID] | None = None
    time_blocks: list[DayTemplateTimeBlock] | None = None
    alarms: list[Alarm] | None = None
    high_level_plan: HighLevelPlan | None = None


@dataclass(kw_only=True)
class CalendarUpdateObject(BaseUpdateObject):
    """Update object for Calendar entity."""

    CLEARABLE = frozenset({"default_event_category"})

    name: str | None = None
    default_event_category: EventCategory | None = None
    sync_enabled: bool | None = None


@dataclass(kw_only=True)
class CalendarEntrySeriesUpdateObject(BaseUpdateObject):
    """Update object for CalendarEntrySeries entity."""

    CLEARABLE = frozenset({"event_category"})

    name: str | None = None
    event_category: EventCategory | None = None
    frequency: TaskFrequency | None = None
    recurrence: list[str] | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    ical_uid: str | None = None
    deleted_at: datetime | None = None


@dataclass(kw_only=True)
class CalendarEntryUpdateObject(BaseUpdateObject):
    """Update object for CalendarEntry entity."""

    CLEARABLE = frozenset({"attendance_status", "category"})

    platform_id: str | None = None
    name: str | None = None
    status: str | None = None
    attendance_status: CalendarEntryAttendanceStatus | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    frequency: TaskFrequency | None = None
    category: EventCategory | None = None
    calendar_entry_series_id: UUID | None = None
    updated_at: datetime | None = None
    ical_uid: str | None = None
    original_starts_at: datetime | None = None
    recurring_platform_id: str | None = None
    # Note: actions is a list, but we typically don't update it directly via update object


@dataclass(kw_only=True)
class DayUpdateObject(BaseUpdateObject):
    """Update object for Day entity."""

    CLEARABLE = frozenset({"starts_at", "ends_at", "high_level_plan"})

    status: DayStatus | None = None
    scheduled_at: datetime | None = None
    starts_at: datetime | None = None
    ends_at: datetime | None = None
    tags: list[DayTag] | None = None
    template_id: UUID | None = None
    time_blocks: list[DayTimeBlock] | None = None
    active_time_block_id: UUID | None = None
    alarms: list[Alarm] | None = None
    high_level_plan: HighLevelPlan | None = None


@dataclass(kw_only=True)
class PushSubscriptionUpdateObject(BaseUpdateObject):
    """Update object for PushSubscription entity."""

    CLEARABLE = frozenset({"device_name"})

    device_name: str | None = None


@dataclass(kw_only=True)
class FactoidUpdateObject(BaseUpdateObject):
    """Update object for Factoid entity."""

    content: str | None = None
    factoid_type: FactoidType | None = None
    criticality: FactoidCriticality | None = None
    user_confirmed: bool | None = None

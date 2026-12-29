"""Domain events related to Calendar aggregates."""

from __future__ import annotations

from dataclasses import dataclass

from lykke.domain.value_objects.update import CalendarUpdateObject

from .base import DomainEvent, EntityUpdatedEvent


@dataclass(frozen=True, kw_only=True)
class CalendarUpdatedEvent(EntityUpdatedEvent[CalendarUpdateObject]):
    """Event raised when a calendar is updated via apply_update()."""


@dataclass(frozen=True, kw_only=True)
class CalendarSyncedEvent(EntityUpdatedEvent[CalendarUpdateObject]):
    """Saves when a calendar was last checked.

    Raised every few minutes, usually without anything having changed, so it is never sent
    to apps: they would reload everything the next time they connect.
    """

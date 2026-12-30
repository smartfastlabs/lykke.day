"""Domain events related to DeviceSession aggregates."""

from __future__ import annotations

from dataclasses import dataclass

from lykke.domain.value_objects.update import DeviceSessionUpdateObject

from .base import EntityUpdatedEvent


@dataclass(frozen=True, kw_only=True)
class DeviceSessionSeenEvent(EntityUpdatedEvent[DeviceSessionUpdateObject]):
    """Saves when a device was last used."""

    is_broadcast = False


@dataclass(frozen=True, kw_only=True)
class DeviceSessionRenamedEvent(EntityUpdatedEvent[DeviceSessionUpdateObject]):
    """Saves what a device is called."""

    is_broadcast = False

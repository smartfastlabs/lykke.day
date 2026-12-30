"""Domain events related to PushSubscription."""

from __future__ import annotations

from dataclasses import dataclass

from lykke.domain.value_objects.update import PushSubscriptionUpdateObject

from .base import EntityUpdatedEvent


@dataclass(frozen=True, kw_only=True)
class PushSubscriptionUpdatedEvent(EntityUpdatedEvent[PushSubscriptionUpdateObject]):
    """Event raised when a device that gets notifications is renamed."""

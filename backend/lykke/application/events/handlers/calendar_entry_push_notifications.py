"""Event handler that sends push notifications when calendar entries change."""

from __future__ import annotations

from typing import ClassVar
from uuid import UUID

from loguru import logger

from lykke.application.background import run_after_commit
from lykke.application.commands.push_subscription import SendPushNotificationCommand
from lykke.application.notifications import (
    build_notification_payload_for_calendar_entry_change,
)
from lykke.application.repositories import (
    CalendarEntryRepositoryReadOnlyProtocol,
    PushSubscriptionRepositoryReadOnlyProtocol,
)
from lykke.domain import value_objects
from lykke.domain.events.base import DomainEvent
from lykke.domain.events.calendar_entry_events import (
    CalendarEntryCreatedEvent,
    CalendarEntryUpdatedEvent,
)

from .base import DomainEventHandler


class CalendarEntryPushNotificationHandler(DomainEventHandler):
    """Sends push notifications when calendar entries are created or updated.

    Cancelled entries go away without a notification.

    For each event, loads all push subscriptions
    and sends a push notification to each one.
    """

    handles: ClassVar[list[type[DomainEvent]]] = [
        CalendarEntryCreatedEvent,
        CalendarEntryUpdatedEvent,
    ]

    calendar_entry_ro_repo: CalendarEntryRepositoryReadOnlyProtocol
    push_subscription_ro_repo: PushSubscriptionRepositoryReadOnlyProtocol

    async def handle(self, event: DomainEvent) -> None:
        """Handle calendar entry events by sending push notifications.

        Args:
            event: The calendar entry event (created/updated)
        """
        # Extract calendar_entry_id from event
        calendar_entry_id: UUID
        change_type: str
        attendance_status_override: (
            value_objects.CalendarEntryAttendanceStatus | None
        ) = None

        if isinstance(event, CalendarEntryCreatedEvent):
            calendar_entry_id = event.calendar_entry_id
            change_type = "created"
        elif isinstance(event, CalendarEntryUpdatedEvent):
            calendar_entry_id = event.calendar_entry_id
            change_type = "edited"
            # Important: event handlers run BEFORE commit. If we re-load the entity
            # from the repository, we may see stale state. Prefer the *new* status
            # (when present) from the update object to avoid notifying when user
            # marks an entry as NOT_GOING / MISSED / etc.
            attendance_status_override = event.update_object.attendance_status
        else:
            logger.warning(f"Unknown calendar entry event type: {type(event)}")
            return

        # Load all push subscriptions for the user
        subscriptions = await self.push_subscription_ro_repo.all()

        if not subscriptions:
            logger.debug("No push subscriptions found")
            return

        try:
            entry = await self.calendar_entry_ro_repo.get(calendar_entry_id)
        except Exception as e:
            logger.error(f"Failed to load calendar entry {calendar_entry_id}: {e}")
            return

        # If user has indicated they will not attend, do not notify.
        attendance_status = attendance_status_override or entry.attendance_status
        if value_objects.CalendarEntryAttendanceStatus.blocks_notifications(
            attendance_status
        ):
            logger.debug(
                f"Skipping calendar entry {change_type} push notification for entry {calendar_entry_id} due to attendance_status={attendance_status}"
            )
            return

        # Build notification payload
        try:
            payload = build_notification_payload_for_calendar_entry_change(
                change_type=change_type,
                entry=entry,
            )
        except Exception as e:
            logger.error(
                f"Failed to build notification payload for entry {calendar_entry_id}: {e}"
            )
            return

        # Not now: event handlers run before the change is saved.
        run_after_commit(
            SendPushNotificationCommand(
                subscriptions=subscriptions,
                content=payload,
                referenced_entities=[
                    value_objects.LLMReferencedEntitySnapshot(
                        entity_type="calendar_entry",
                        entity_id=calendar_entry_id,
                    )
                ],
            )
        )

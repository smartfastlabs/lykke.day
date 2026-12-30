"""Domain event handlers.

Handlers are registered at application startup by instantiating them.
Each handler connects to the blinker signal for the event types it handles.
"""

from .base import DomainEventHandler
from .calendar_entry_push_notifications import CalendarEntryPushNotificationHandler
from .task_status_logger import TaskStatusLoggerHandler

__all__ = [
    "CalendarEntryPushNotificationHandler",
    "DomainEventHandler",
    "TaskStatusLoggerHandler",
]

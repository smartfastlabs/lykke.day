"""Sync-related value objects for calendar synchronization."""

from enum import Enum


class CalendarSyncError(str, Enum):
    """Why a calendar's last sync didn't work."""

    # Google no longer accepts the saved sign-in; retrying won't help.
    RECONNECT = "RECONNECT"
    # Anything else, such as being offline. Retried automatically.
    FAILED = "FAILED"

"""Calendars table definition."""

from sqlalchemy import Boolean, Column, ForeignKey, Index, Integer, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class Calendar(Base):
    """Calendar table for storing user calendars."""

    __tablename__ = "calendars"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    auth_token_id = Column(Uuid, ForeignKey("auth_tokens.id"), nullable=True)
    platform_id = Column(String, nullable=False)
    platform = Column(String, nullable=False)
    default_event_category = Column(String)
    sync_enabled = Column(Boolean, nullable=False)
    sync_token = Column(String, nullable=True)
    last_sync_at = Column(UtcDateTime)
    last_full_sync_at = Column(UtcDateTime, nullable=True)
    next_sync_at = Column(UtcDateTime, nullable=True)
    sync_error = Column(String, nullable=True)  # CalendarSyncError enum as string
    sync_failures = Column(Integer, nullable=False)

    __table_args__ = (Index("idx_calendars_user_id", "user_id"),)

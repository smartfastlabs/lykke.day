"""Calendar entry series table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class CalendarEntrySeries(Base):
    """CalendarEntrySeries table for storing recurring event series."""

    __tablename__ = "calendar_entry_series"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    calendar_id = Column(Uuid, ForeignKey("calendars.id"), nullable=False)
    name = Column(String, nullable=False)
    platform_id = Column(String, nullable=False)
    platform = Column(String, nullable=False)
    frequency = Column(String, nullable=False)  # TaskFrequency enum as string
    event_category = Column(String)  # EventCategory enum as string
    recurrence = Column(JSON(none_as_null=True))  # Recurrence rules from provider (e.g., Google)
    starts_at = Column(UtcDateTime)
    ends_at = Column(UtcDateTime)
    created_at = Column(UtcDateTime, nullable=False)
    updated_at = Column(UtcDateTime, nullable=False)
    ical_uid = Column(String, nullable=True)
    deleted_at = Column(UtcDateTime, nullable=True)

    __table_args__ = (
        Index("idx_calendar_entry_series_user_id", "user_id"),
        Index("idx_calendar_entry_series_calendar_id", "calendar_id"),
        Index("idx_calendar_entry_series_platform_id", "platform_id"),
        Index("idx_calendar_entry_series_ical_uid", "ical_uid"),
    )

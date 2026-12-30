"""Calendar entries table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base
from .mixins import HasDateMixin


class CalendarEntry(HasDateMixin, Base):
    """CalendarEntry table for storing calendar entries."""

    __tablename__ = "calendar_entries"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    calendar_id = Column(Uuid, ForeignKey("calendars.id"), nullable=False)
    calendar_entry_series_id = Column(
        Uuid, ForeignKey("calendar_entry_series.id")
    )
    platform_id = Column(String, nullable=False)
    platform = Column(String, nullable=False)
    status = Column(String, nullable=False)
    attendance_status = Column(String, nullable=True)
    starts_at = Column(UtcDateTime, nullable=False)
    frequency = Column(String, nullable=False)  # TaskFrequency enum as string
    category = Column(String)  # TaskCategory enum as string
    ends_at = Column(UtcDateTime)
    created_at = Column(UtcDateTime, nullable=False)
    updated_at = Column(UtcDateTime, nullable=False)
    actions = Column(JSON(none_as_null=True))  # list[Action]
    ical_uid = Column(String, nullable=True)
    original_starts_at = Column(UtcDateTime, nullable=True)
    recurring_platform_id = Column(String, nullable=True)

    __table_args__ = (
        Index("idx_calendar_entries_date", "date"),
        Index("idx_calendar_entries_day_id", "day_id"),
        Index("idx_calendar_entries_calendar_id", "calendar_id"),
        Index("idx_calendar_entries_user_id", "user_id"),
        Index("idx_calendar_entries_series_id", "calendar_entry_series_id"),
        Index("idx_calendar_entries_ical_uid", "ical_uid"),
        Index("idx_calendar_entries_recurring_platform_id", "recurring_platform_id"),
    )

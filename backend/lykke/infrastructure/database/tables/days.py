"""Days table definition."""

from sqlalchemy import JSON, Column, Date, ForeignKey, Index, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class Day(Base):
    """Day table for storing scheduled days."""

    __tablename__ = "days"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    date = Column(Date, nullable=False)
    template = Column(JSON(none_as_null=True))  # DayTemplate | None
    tags = Column(JSON(none_as_null=True))  # list[DayTag]
    status = Column(String, nullable=False)  # DayStatus enum as string
    scheduled_at = Column(UtcDateTime)
    starts_at = Column(UtcDateTime)
    ends_at = Column(UtcDateTime)
    time_blocks = Column(JSON(none_as_null=True))  # list[DayTimeBlock]
    active_time_block_id = Column(Uuid)  # UUID | None
    alarms = Column(JSON(none_as_null=True))  # list[Alarm]
    high_level_plan = Column(JSON(none_as_null=True))  # HighLevelPlan | None

    __table_args__ = (
        Index("idx_days_date", "date"),
        Index("idx_days_user_id", "user_id"),
    )

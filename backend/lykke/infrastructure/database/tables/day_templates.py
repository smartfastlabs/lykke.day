"""Day templates table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Time, Uuid

from .base import Base


class DayTemplate(Base):
    """Day template table for storing reusable day templates."""

    __tablename__ = "day_templates"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    slug = Column(String, nullable=False)
    start_time = Column(Time)
    end_time = Column(Time)
    icon = Column(String)
    routine_definition_ids = Column(JSON(none_as_null=True))  # list[UUID]
    time_blocks = Column(JSON(none_as_null=True))  # list[DayTemplateTimeBlock]
    alarms = Column(JSON(none_as_null=True))  # list[Alarm]
    high_level_plan = Column(JSON(none_as_null=True))  # HighLevelPlan | None

    __table_args__ = (
        Index("idx_day_templates_user_id", "user_id"),
        Index("idx_day_templates_user_slug", "user_id", "slug", unique=True),
    )

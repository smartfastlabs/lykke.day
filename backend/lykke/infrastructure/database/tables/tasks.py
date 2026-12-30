"""Tasks table definition."""

from sqlalchemy import JSON, Column, Date, ForeignKey, Index, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base
from .mixins import HasDateMixin


class Task(HasDateMixin, Base):
    """Task table for storing scheduled tasks."""

    __tablename__ = "tasks"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    scheduled_date = Column(Date, nullable=False)
    name = Column(String, nullable=False)
    status = Column(String, nullable=False)  # TaskStatus enum as string
    type = Column(String, nullable=False)  # TaskType enum as string
    description = Column(String, nullable=True)
    category = Column(String, nullable=False)  # TaskCategory enum as string
    frequency = Column(String, nullable=False)  # TaskFrequency enum as string
    completed_at = Column(UtcDateTime)
    snoozed_until = Column(UtcDateTime)
    time_window = Column(JSON(none_as_null=True))  # TimeWindow | None
    routine_definition_id = Column(Uuid, ForeignKey("routine_definitions.id"))
    tags = Column(JSON(none_as_null=True))  # list[TaskTag]
    actions = Column(JSON(none_as_null=True))  # list[Action]

    __table_args__ = (
        Index("idx_tasks_date", "date"),
        Index("idx_tasks_day_id", "day_id"),
        Index("idx_tasks_routine_definition_id", "routine_definition_id"),
        Index("idx_tasks_user_id", "user_id"),
    )

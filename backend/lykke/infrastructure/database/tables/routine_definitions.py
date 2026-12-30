"""Routine definitions table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Uuid

from .base import Base


class RoutineDefinition(Base):
    """RoutineDefinition table for storing recurring routine definitions."""

    __tablename__ = "routine_definitions"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)  # TaskCategory enum as string
    routine_definition_schedule = Column(JSON(none_as_null=True), nullable=False)  # RecurrenceSchedule
    description = Column(String, nullable=False)
    time_window = Column(JSON(none_as_null=True))  # TimeWindow
    tasks = Column(JSON(none_as_null=True))  # list[RoutineDefinitionTask]

    __table_args__ = (Index("idx_routine_definitions_user_id", "user_id"),)

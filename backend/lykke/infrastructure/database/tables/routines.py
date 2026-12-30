"""Routines table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base
from .mixins import HasDateMixin


class Routine(HasDateMixin, Base):
    """Routine table for storing scheduled routine instances."""

    __tablename__ = "routines"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    routine_definition_id = Column(
        Uuid, ForeignKey("routine_definitions.id"), nullable=False
    )
    name = Column(String, nullable=False)
    category = Column(String, nullable=False)  # TaskCategory enum as string
    description = Column(String, nullable=False)
    status = Column(String, nullable=False)  # TaskStatus enum as string
    snoozed_until = Column(UtcDateTime)
    time_window = Column(JSON(none_as_null=True))  # TimeWindow | None

    __table_args__ = (
        Index("idx_routines_date", "date"),
        Index("idx_routines_day_id", "day_id"),
        Index("idx_routines_routine_definition_id", "routine_definition_id"),
        Index("idx_routines_user_id", "user_id"),
    )

"""Routines table definition."""

from sqlalchemy import JSON, Column, Index, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base
from .mixins import HasDateMixin


class Routine(HasDateMixin, Base):
    """Routine table for storing scheduled routine instances."""

    __tablename__ = "routines"

    id = Column(Uuid, primary_key=True)
    # Not a foreign key: what happened stays when its definition is deleted.
    routine_definition_id = Column(Uuid, nullable=False)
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
    )

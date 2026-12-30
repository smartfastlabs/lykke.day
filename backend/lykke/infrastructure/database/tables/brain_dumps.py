"""Brain dumps table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Text, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base
from .mixins import HasDateMixin


class BrainDump(HasDateMixin, Base):
    """Brain dump table for storing captured entries."""

    __tablename__ = "brain_dumps"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    text = Column(Text, nullable=False)
    status = Column(String, nullable=False)  # BrainDumpStatus enum as string
    type = Column(String, nullable=False)  # BrainDumpType enum as string
    llm_run_result = Column(JSON(none_as_null=True), nullable=True)
    created_at = Column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("idx_brain_dumps_date", "date"),
        Index("idx_brain_dumps_day_id", "day_id"),
        Index("idx_brain_dumps_user_id", "user_id"),
    )

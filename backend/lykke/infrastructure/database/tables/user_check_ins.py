"""User check-ins table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Text, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class UserCheckIn(Base):
    """User check-ins: user- or LLM-authored status/wellbeing entries."""

    __tablename__ = "user_check_ins"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    source = Column(String, nullable=False)  # UserCheckInSource enum as string
    source_name = Column(String, nullable=True)  # e.g. user_status_use_case
    source_metadata = Column(JSON(none_as_null=True), nullable=True)  # usecase, provider, etc.
    checkin_at = Column(UtcDateTime, nullable=False)
    created_at = Column(UtcDateTime, nullable=False)
    text = Column(Text, nullable=True)
    scores = Column(JSON(none_as_null=True), nullable=True)  # arbitrary dimensions: { "mood": 62, ... }

    __table_args__ = (
        Index("idx_user_check_ins_user_id_checkin_at", "user_id", "checkin_at"),
        Index("idx_user_check_ins_user_id_source_checkin_at", "user_id", "source", "checkin_at"),
        Index("idx_user_check_ins_user_id", "user_id"),
    )


user_check_ins_tbl = UserCheckIn.__table__

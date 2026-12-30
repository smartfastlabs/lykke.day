"""Triggers table definition."""

from sqlalchemy import Column, ForeignKey, Index, String, Uuid

from .base import Base


class Trigger(Base):
    """Trigger table for storing user-defined trigger definitions."""

    __tablename__ = "triggers"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)

    __table_args__ = (Index("idx_triggers_user_id", "user_id"),)

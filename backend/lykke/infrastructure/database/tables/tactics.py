"""Tactics table definition."""

from sqlalchemy import Column, ForeignKey, Index, String, Uuid

from .base import Base


class Tactic(Base):
    """Tactic table for storing user-defined tactic definitions."""

    __tablename__ = "tactics"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)

    __table_args__ = (Index("idx_tactics_user_id", "user_id"),)

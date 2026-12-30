"""Tactics table definition."""

from sqlalchemy import Column, String, Uuid

from .base import Base


class Tactic(Base):
    """Tactic table for storing user-defined tactic definitions."""

    __tablename__ = "tactics"

    id = Column(Uuid, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)

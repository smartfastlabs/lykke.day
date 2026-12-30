"""Triggers table definition."""

from sqlalchemy import Column, String, Uuid

from .base import Base


class Trigger(Base):
    """Trigger table for storing user-defined trigger definitions."""

    __tablename__ = "triggers"

    id = Column(Uuid, primary_key=True)
    name = Column(String, nullable=False)
    description = Column(String, nullable=False)

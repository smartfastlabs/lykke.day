"""Shared SQLAlchemy table mixins."""

from sqlalchemy import Column, Date, Uuid


class HasDateMixin:
    """Add day-scoped date and day_id columns to a table."""

    date = Column(Date, nullable=False)
    day_id = Column(Uuid, nullable=False)

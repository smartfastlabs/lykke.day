"""Credentials table definition."""

from sqlalchemy import CheckConstraint, Column, Integer, String

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class CredentialsRow(Base):
    """What the password is checked against, in the only row.

    Kept apart from the settings, so that nothing that handles those has it.
    """

    __tablename__ = "credentials"

    id = Column(Integer, primary_key=True)
    hashed_password = Column(String(length=1024), nullable=False)
    updated_at = Column(UtcDateTime, nullable=False)

    __table_args__ = (CheckConstraint("id = 1", name="only_one_row"),)

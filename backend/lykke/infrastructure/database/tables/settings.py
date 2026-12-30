"""Settings table definition."""

from sqlalchemy import JSON, CheckConstraint, Column, Integer

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class SettingsRow(Base):
    """The settings, in the only row."""

    __tablename__ = "settings"

    id = Column(Integer, primary_key=True)
    data = Column(JSON(none_as_null=True), nullable=False)  # Settings
    updated_at = Column(UtcDateTime, nullable=False)

    __table_args__ = (CheckConstraint("id = 1", name="only_one_row"),)

"""UseCase configs table definition."""

from sqlalchemy import JSON, Column, Index, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class UseCaseConfig(Base):
    """UseCase config table for storing user-specific usecase configurations."""

    __tablename__ = "usecase_configs"

    id = Column(Uuid, primary_key=True)
    usecase = Column(String, nullable=False)
    config = Column(JSON(none_as_null=True), nullable=False)
    created_at = Column(UtcDateTime, nullable=False)
    updated_at = Column(UtcDateTime, nullable=True)

    __table_args__ = (Index("idx_usecase_configs_usecase", "usecase", unique=True),)

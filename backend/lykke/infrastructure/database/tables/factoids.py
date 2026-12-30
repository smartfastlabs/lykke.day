"""Factoids table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, Integer, String, Text, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class Factoid(Base):
    """Factoid table for storing user factoids."""

    __tablename__ = "factoids"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    factoid_type = Column(String, nullable=False)  # FactoidType enum as string
    criticality = Column(String, nullable=False)  # FactoidCriticality enum as string
    content = Column(Text, nullable=False)  # Factoid content
    embedding = Column(
        JSON(none_as_null=True), nullable=True
    )  # For semantic search (vector embeddings)
    ai_suggested = Column(
        String, nullable=False, default="false"
    )  # AI marked as important (stored as string for compatibility)
    user_confirmed = Column(
        String, nullable=False, default="false"
    )  # User confirmed criticality (stored as string for compatibility)
    last_accessed = Column(UtcDateTime, nullable=False)
    access_count = Column(Integer, nullable=False, default=0)
    meta = Column(JSON(none_as_null=True))  # Additional meta
    created_at = Column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("idx_factoids_user_id", "user_id"),
        Index("idx_factoids_criticality", "criticality"),
        Index("idx_factoids_factoid_type", "factoid_type"),
        Index("idx_factoids_user_criticality", "user_id", "criticality"),
    )

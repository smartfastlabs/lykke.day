"""Bot personalities table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Text, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class BotPersonality(Base):
    """Bot personality table for storing AI bot personality configurations."""

    __tablename__ = "bot_personalities"

    id = Column(Uuid, primary_key=True)
    user_id = Column(
        Uuid, ForeignKey("users.id"), nullable=True
    )  # None for system defaults
    name = Column(String, nullable=False)
    base_bot_personality_id = Column(
        Uuid, ForeignKey("bot_personalities.id"), nullable=True
    )  # Inherits from base
    system_prompt = Column(Text, nullable=False)  # Base personality instructions
    user_amendments = Column(Text, nullable=False, default="")  # User customizations
    meta = Column(JSON(none_as_null=True))  # Additional config
    created_at = Column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("idx_bot_personalities_user_id", "user_id"),
        Index("idx_bot_personalities_base_id", "base_bot_personality_id"),
    )

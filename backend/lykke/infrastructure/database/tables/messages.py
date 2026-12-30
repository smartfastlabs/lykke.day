"""Messages table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Text, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base
from .mixins import HasDateMixin


class Message(HasDateMixin, Base):
    """Message table for storing individual messages."""

    __tablename__ = "messages"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    role = Column(String, nullable=False)  # MessageRole enum as string
    type = Column(
        String, nullable=False, server_default="UNKNOWN"
    )  # MessageType enum as string
    content = Column(Text, nullable=False)  # Message text
    meta = Column(JSON(none_as_null=True))  # Provider-specific data
    llm_run_result = Column(JSON(none_as_null=True), nullable=True)  # LLMRunResultSnapshot
    triggered_by = Column(String, nullable=True)
    created_at = Column(UtcDateTime, nullable=False)

    __table_args__ = (
        Index("idx_messages_date", "date"),
        Index("idx_messages_day_id", "day_id"),
        Index("idx_messages_user_id", "user_id"),
        Index("idx_messages_created_at", "created_at"),
        Index("idx_messages_user_created", "user_id", "created_at"),
    )

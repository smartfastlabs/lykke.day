"""Push notifications table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Text, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base
from .mixins import HasDateMixin


class PushNotification(HasDateMixin, Base):
    """Push notification table for tracking sent push notifications."""

    __tablename__ = "push_notifications"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    push_subscription_ids = Column(JSON, nullable=False)  # list[UUID]
    content = Column(Text, nullable=False)  # JSON string of the notification payload
    status = Column(
        String, nullable=False
    )  # "success", "failed", "partial_failure", "skipped"
    error_message = Column(Text, nullable=True)
    sent_at = Column(UtcDateTime, nullable=False)
    # Smart notification metadata (optional for non-LLM pushes)
    message = Column(Text, nullable=True)
    priority = Column(String, nullable=True)  # "high", "medium", "low"
    message_hash = Column(String, nullable=True)  # SHA256 hash for deduplication
    triggered_by = Column(
        String, nullable=True
    )  # "scheduled", "task_status_change", etc.
    llm_snapshot = Column(JSON(none_as_null=True), nullable=True)
    referenced_entities = Column(JSON(none_as_null=True), nullable=True)

    __table_args__ = (
        Index("idx_push_notifications_date", "date"),
        Index("idx_push_notifications_day_id", "day_id"),
        Index("idx_push_notifications_user_id", "user_id"),
        Index("idx_push_notifications_status", "status"),
        Index("idx_push_notifications_sent_at", "sent_at"),
        Index("idx_push_notifications_message_hash", "message_hash"),
        Index("idx_push_notifications_user_sent_at", "user_id", "sent_at"),
        Index("idx_push_notifications_message_hash_sent_at", "message_hash", "sent_at"),
    )

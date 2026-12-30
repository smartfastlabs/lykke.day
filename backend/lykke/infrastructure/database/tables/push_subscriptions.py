"""Push subscriptions table definition."""

from sqlalchemy import Column, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class PushSubscription(Base):
    """Push subscription table for storing web push subscriptions."""

    __tablename__ = "push_subscriptions"

    id = Column(Uuid, primary_key=True)
    device_name = Column(String)
    endpoint = Column(String, nullable=False)
    p256dh = Column(String, nullable=False)
    auth = Column(String, nullable=False)
    created_at = Column(UtcDateTime, nullable=False)

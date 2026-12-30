"""Device sessions table definition."""

from sqlalchemy import Column, ForeignKey, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class DeviceSession(Base):
    """A signed-in device. Stores only a hash of the device's token."""

    __tablename__ = "device_sessions"

    id = Column(Uuid, primary_key=True)
    user_id = Column(
        Uuid, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash = Column(String(length=64), nullable=False, unique=True)
    name = Column(String, nullable=False)
    created_at = Column(UtcDateTime, nullable=False)
    last_seen_at = Column(UtcDateTime, nullable=False)

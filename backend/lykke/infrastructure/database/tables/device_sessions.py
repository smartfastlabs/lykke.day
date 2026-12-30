"""Device sessions table definition."""

from sqlalchemy import Column, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID as PGUUID

from .base import Base


class DeviceSession(Base):
    """A signed-in device. Stores only a hash of the device's token."""

    __tablename__ = "device_sessions"

    id = Column(PGUUID, primary_key=True)
    user_id = Column(
        PGUUID, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True
    )
    token_hash = Column(String(length=64), nullable=False, unique=True)
    name = Column(String, nullable=False)
    created_at = Column(DateTime(timezone=True), nullable=False)
    last_seen_at = Column(DateTime(timezone=True), nullable=False)

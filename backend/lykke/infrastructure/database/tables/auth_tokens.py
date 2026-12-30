"""Auth tokens table definition."""

from sqlalchemy import JSON, Column, ForeignKey, Index, String, Text, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class AuthToken(Base):
    """Auth token table for storing OAuth tokens."""

    __tablename__ = "auth_tokens"

    id = Column(Uuid, primary_key=True)
    user_id = Column(Uuid, ForeignKey("users.id"), nullable=False)
    platform = Column(String, nullable=False)
    token = Column(Text, nullable=False)
    refresh_token = Column(Text)
    token_uri = Column(Text)
    client_id = Column(Text)
    client_secret = Column(Text)
    scopes = Column(JSON(none_as_null=True))
    expires_at = Column(UtcDateTime)
    created_at = Column(UtcDateTime, nullable=False)

    __table_args__ = (Index("idx_auth_tokens_user_id", "user_id"),)

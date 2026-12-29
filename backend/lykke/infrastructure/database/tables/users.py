"""Users table definition."""

from sqlalchemy import Column, DateTime, String
from sqlalchemy.dialects.postgresql import JSONB, UUID as PGUUID

from .base import Base


class User(Base):
    """The install's owner.

    `hashed_password` is only set on the owner. A database that came from the hosted
    version can hold other rows; they keep their data but can't sign in.
    """

    __tablename__ = "users"

    id = Column(PGUUID, primary_key=True)
    name = Column(String, nullable=True)
    phone_number = Column(String, nullable=True, unique=True, index=True)
    hashed_password = Column(String(length=1024), nullable=True)
    settings = Column(JSONB)  # UserSetting as JSONB
    created_at = Column(DateTime, nullable=False)
    updated_at = Column(DateTime, nullable=True)

"""Users table definition."""

from sqlalchemy import JSON, Column, String, Uuid

from lykke.infrastructure.database.types import UtcDateTime

from .base import Base


class User(Base):
    """The install's owner.

    `hashed_password` is only set on the owner. A database that came from the hosted
    version can hold other rows; they keep their data but can't sign in.
    """

    __tablename__ = "users"

    id = Column(Uuid, primary_key=True)
    name = Column(String, nullable=True)
    hashed_password = Column(String(length=1024), nullable=True)
    settings = Column(JSON(none_as_null=True))  # UserSetting as JSON(none_as_null=True)
    created_at = Column(UtcDateTime, nullable=False)
    updated_at = Column(UtcDateTime, nullable=True)

"""Auth schemas."""

from datetime import datetime

from pydantic import Field

from .base import BaseEntitySchema, BaseSchema


class LoginSchema(BaseSchema):
    """A one-time code, the only thing needed to sign in."""

    code: str = Field(min_length=1, max_length=50)


class LoginCodeSchema(BaseSchema):
    """A new code for signing in on another device."""

    code: str
    expires_at: datetime
    # An image as a data: URL. Null if other devices can't open Lykke's address.
    qr_code: str | None = None


class DeviceSessionSchema(BaseEntitySchema):
    """A signed-in device."""

    name: str
    created_at: datetime
    last_seen_at: datetime
    # Whether it's the device that asks.
    is_current: bool

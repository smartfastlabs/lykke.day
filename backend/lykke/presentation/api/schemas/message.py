"""Message schema."""

from datetime import datetime
from typing import Annotated, Any
from uuid import UUID

from pydantic import StringConstraints

from .base import BaseEntitySchema, BaseSchema


class MessageSchema(BaseEntitySchema):
    """API schema for Message entity."""

    user_id: UUID
    role: str
    content: str
    meta: dict[str, Any] | None = None
    triggered_by: str | None = None
    created_at: datetime


class SendMessageRequestSchema(BaseSchema):
    """API schema for sending a message."""

    content: Annotated[
        str, StringConstraints(strip_whitespace=True, min_length=1, max_length=10_000)
    ]


class SendMessageResponseSchema(BaseSchema):
    """API schema for the response after sending a message."""

    user_message: MessageSchema
    assistant_message: MessageSchema | None = None

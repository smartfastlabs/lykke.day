"""UseCase config schemas."""

from typing import TYPE_CHECKING

from pydantic import Field

from .base import BaseSchema

if TYPE_CHECKING:
    pass


class NotificationUseCaseConfigSchema(BaseSchema):
    """Schema for notification usecase config (typed)."""

    user_amendments: list[str] = Field(default_factory=list)
    rendered_prompt: str | None = None
    send_acknowledgment: bool | None = None


class UserStatusCheckInPreviewSchema(BaseSchema):
    """Schema for generated user status check-in previews."""

    text: str | None = None
    scores: dict[str, float] = Field(default_factory=dict)

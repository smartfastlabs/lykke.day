"""LLM preview schemas."""

from datetime import datetime
from typing import Any

from pydantic import Field

from lykke.domain.value_objects import LLMProvider

from .base import BaseSchema
from .push_notification import ReferencedEntitySchema


class SystemPromptPreviewSchema(BaseSchema):
    """API schema for a rendered system prompt."""

    rendered_prompt: str


class LLMRunResultSnapshotSchema(BaseSchema):
    """API schema for what an LLM run sends to the provider."""

    current_time: datetime
    llm_provider: LLMProvider
    system_prompt: str
    referenced_entities: list[ReferencedEntitySchema] = Field(default_factory=list)
    messages: list[dict[str, Any]] | None = None
    tools: list[dict[str, Any]] | None = None
    tool_choice: Any = None
    model_params: dict[str, Any] | None = None

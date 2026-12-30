"""Unit tests for prompt rendering helpers."""

from __future__ import annotations

from datetime import UTC, date as dt_date, datetime

import pytest
from dobles import allow

from lykke.application.llm import render_general_system_prompt, render_system_prompt
from lykke.application.llm.prompt_rendering import render_context_prompt
from lykke.application.repositories import UseCaseConfigRepositoryReadOnlyProtocol
from lykke.core.utils.dates import DayClock
from lykke.domain import value_objects
from lykke.domain.entities import (
    DayEntity,
    DayTemplateEntity,
    MessageEntity,
)
from lykke.domain.value_objects import UserSettings
from tests.support.dobles import create_repo_double


def test_render_context_prompt_serializes_llm_prompt_context() -> None:
    current_time = datetime(2026, 1, 31, 8, 30, tzinfo=UTC)
    day_date = dt_date(2026, 1, 31)
    template = DayTemplateEntity(slug="default")
    day = DayEntity.create_for_date(day_date, template=template)

    prompt_context = value_objects.LLMPromptContext(
        day=day,
        tasks=[],
        routines=[],
        calendar_entries=[],
        brain_dumps=[],
        factoids=[],
        messages=[],
        push_notifications=[],
    )

    inbound_message = MessageEntity(
        role=value_objects.MessageRole.USER,
        type=value_objects.MessageType.CHAT_INBOUND,
        content="Hello from chat",
        created_at=current_time,
    )

    rendered = render_context_prompt(
        usecase="process_chat_message",
        prompt_context=prompt_context,
        current_time=current_time,
        day_clock=DayClock(),
        extra_template_vars={"inbound_message": inbound_message},
    )

    assert rendered.startswith("Current time")


@pytest.mark.asyncio
async def test_render_system_prompt_uses_base_personality_slug() -> None:
    """Ensure system prompt includes base personality template."""
    user_settings = UserSettings(
        name="Test", template_defaults=["default"] * 7, base_personality_slug="direct"
    )

    usecase_config_repo = create_repo_double(UseCaseConfigRepositoryReadOnlyProtocol)
    allow(usecase_config_repo).search.and_return([])

    result = await render_system_prompt(
        usecase="notification",
        user_settings=user_settings,
        usecase_config_ro_repo=usecase_config_repo,
    )

    assert "# Role" in result
    assert "# Goals" in result
    assert "# Personality Layer: Direct" in result
    assert "direct, no-nonsense tone" in result


def test_render_general_system_prompt_excludes_usecase_specific_instructions() -> None:
    """General prompt preview should not include smart notification directives."""
    user_settings = UserSettings(
        name="Test", template_defaults=["default"] * 7, base_personality_slug="direct"
    )

    result = render_general_system_prompt(user_settings=user_settings)

    assert "direct, no-nonsense tone" in result
    assert "smart notification" not in result.lower()

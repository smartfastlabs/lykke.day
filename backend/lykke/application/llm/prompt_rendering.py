"""Helpers for rendering LLM prompts."""

from __future__ import annotations

from datetime import datetime
from typing import Any

from lykke.application.repositories import UseCaseConfigRepositoryReadOnlyProtocol
from lykke.core.utils.dates import DayClock
from lykke.core.utils.day_context_serialization import serialize_day_context
from lykke.core.utils.templates import (
    render,
    render_usecase,
    resolve_base_personality_slug,
)
from lykke.domain import value_objects


async def fetch_user_amendments(
    usecase: str,
    usecase_config_ro_repo: UseCaseConfigRepositoryReadOnlyProtocol,
) -> list[str]:
    """Fetch user amendments for the given usecase."""
    configs = await usecase_config_ro_repo.search(
        value_objects.UseCaseConfigQuery(usecase=usecase)
    )
    if not configs:
        return []

    config = configs[0].config
    user_amendments = config.get("user_amendments", [])
    if isinstance(user_amendments, list):
        return user_amendments
    return []


async def render_system_prompt(
    *,
    usecase: str,
    user_settings: value_objects.UserSettings,
    usecase_config_ro_repo: UseCaseConfigRepositoryReadOnlyProtocol,
) -> str:
    """Render the system prompt for a usecase."""
    user_amendments = await fetch_user_amendments(usecase, usecase_config_ro_repo)
    return render_usecase(
        usecase,
        "system",
        user_amendments=user_amendments,
        base_personality_slug=user_settings.base_personality_slug,
        llm_personality_amendments=user_settings.llm_personality_amendments,
        user_name=user_settings.name or "the user",
        user_timezone=user_settings.timezone,
    )


def render_general_system_prompt(*, user_settings: value_objects.UserSettings) -> str:
    """Render the general LLM system prompt without usecase instructions."""
    return render(
        "usecases/base_system.j2",
        base_personality_slug=resolve_base_personality_slug(user_settings.base_personality_slug),
        llm_personality_amendments=user_settings.llm_personality_amendments,
        user_name=user_settings.name or "the user",
        user_timezone=user_settings.timezone,
        user_amendments=[],
    )


def render_context_prompt(
    *,
    usecase: str,
    prompt_context: value_objects.LLMPromptContext,
    current_time: datetime,
    day_clock: DayClock,
    extra_template_vars: dict[str, Any],
) -> str:
    """Render the context prompt for a usecase."""
    context_json = serialize_day_context(
        prompt_context, current_time=current_time, day_clock=day_clock
    )
    return render_usecase(
        usecase,
        "context",
        context=prompt_context,
        context_json=context_json,
        current_time=current_time,
        today=day_clock.date_of(current_time),
        **extra_template_vars,
    )


def render_ask_prompt(*, usecase: str, extra_template_vars: dict[str, Any]) -> str:
    """Render the ask prompt for a usecase."""
    return render_usecase(usecase, "ask", **extra_template_vars)


def combine_system_prompt(*, system_prompt: str, context_prompt: str) -> str:
    """Combine system and context prompts into a single system prompt."""
    system_text = system_prompt.strip()
    context_text = context_prompt.strip()
    if system_text and context_text:
        return f"{system_text}\n\n{context_text}"
    return system_text or context_text

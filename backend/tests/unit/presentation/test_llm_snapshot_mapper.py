"""Tests for the LLM snapshot returned by the preview route."""

import json
from datetime import datetime
from uuid import uuid4
from zoneinfo import ZoneInfo

import pytest

from lykke.core.utils.serialization import dataclass_to_json_dict
from lykke.domain import value_objects
from lykke.presentation.api.schemas.mappers import map_llm_run_result_snapshot_to_schema


@pytest.mark.parametrize("timezone", ["UTC", "America/Chicago"])
def test_snapshot_schema_keeps_the_same_json(timezone: str) -> None:
    snapshot = value_objects.LLMRunResultSnapshot(
        current_time=datetime(2026, 3, 8, 9, 30, 0, 123, tzinfo=ZoneInfo(timezone)),
        llm_provider=value_objects.LLMProvider.OPENAI,
        system_prompt="system",
        referenced_entities=[
            value_objects.LLMReferencedEntitySnapshot(
                entity_type="task", entity_id=uuid4()
            )
        ],
        messages=[{"role": "user", "content": [{"type": "text", "text": "ask"}]}],
        tools=[{"name": "reply", "parameters": {"required": ["message"]}}],
        tool_choice={"name": "reply"},
        model_params={"temperature": 0},
    )

    schema = map_llm_run_result_snapshot_to_schema(snapshot)

    assert json.loads(schema.model_dump_json()) == dataclass_to_json_dict(snapshot)

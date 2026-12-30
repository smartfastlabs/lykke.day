"""Unit tests for picking an LLM gateway."""

import pytest

from lykke.core.config import app_config
from lykke.core.exceptions import DomainError
from lykke.domain.value_objects import LLMProvider
from lykke.infrastructure.gateways.llm_gateway_factory import InfraLLMGatewayFactory


@pytest.mark.parametrize("provider", list(LLMProvider))
def test_a_provider_needs_its_key(
    monkeypatch: pytest.MonkeyPatch, provider: LLMProvider
) -> None:
    for other in LLMProvider:
        key = "" if other is provider else "test-key"
        monkeypatch.setitem(vars(app_config), f"{other.name}_API_KEY", key)

    with pytest.raises(DomainError, match=f"{provider.name}_API_KEY is not configured"):
        InfraLLMGatewayFactory().create_gateway(provider)

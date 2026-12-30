"""Unit tests for ListBasePersonalitiesHandler."""

import pytest

from lykke.application.queries.list_base_personalities import (
    ListBasePersonalitiesHandler,
    ListBasePersonalitiesQuery,
)
from lykke.domain.value_objects import UserSettings
from tests.support.dobles import create_read_only_repos_double


class _RepositoryFactory:
    def __init__(self, ro_repos: object) -> None:
        self._ro_repos = ro_repos

    def create(self) -> object:
        return self._ro_repos


@pytest.mark.asyncio
async def test_list_base_personalities_includes_defaults() -> None:
    """Ensure base personalities list includes expected slugs."""
    handler = ListBasePersonalitiesHandler(
        user_settings=UserSettings(name="Test"),
        repository_factory=_RepositoryFactory(create_read_only_repos_double()),
    )

    result = await handler.handle(ListBasePersonalitiesQuery())

    slugs = {personality.slug for personality in result}
    assert "default" in slugs
    assert "calm_coach" in slugs
    assert "direct" in slugs
    assert "cheerful" in slugs
    assert "analytical" in slugs
    assert "_base" not in slugs

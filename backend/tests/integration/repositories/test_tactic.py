"""Integration tests for TacticRepository."""

from uuid import uuid4

import pytest

from lykke.core.exceptions import NotFoundError
from lykke.domain.entities import TacticEntity


@pytest.mark.asyncio
async def test_get(tactic_repo):
    """Test getting a tactic by ID."""
    tactic = TacticEntity(
        name="Guided meditation",
        description="Short calming meditation",
    )
    await tactic_repo.put(tactic)

    result = await tactic_repo.get(tactic.id)

    assert result.id == tactic.id
    assert result.name == "Guided meditation"


@pytest.mark.asyncio
async def test_get_not_found(tactic_repo):
    """Test getting a non-existent tactic raises NotFoundError."""
    with pytest.raises(NotFoundError):
        await tactic_repo.get(uuid4())


@pytest.mark.asyncio
async def test_put(tactic_repo):
    """Test creating a new tactic."""
    tactic = TacticEntity(
        name="Quick journal entry",
        description="Write a few sentences",
    )

    result = await tactic_repo.put(tactic)

    assert result.name == "Quick journal entry"
    assert result.description == "Write a few sentences"


@pytest.mark.asyncio
async def test_all(tactic_repo):
    """Test getting all tactics."""
    tactic1 = TacticEntity(
        name="Walk outside",
        description="Short walk to reset",
    )
    tactic2 = TacticEntity(
        name="Box breathing",
        description="Inhale 4, hold 4, exhale 4, hold 4",
    )
    await tactic_repo.put(tactic1)
    await tactic_repo.put(tactic2)

    all_tactics = await tactic_repo.all()

    ids = [t.id for t in all_tactics]
    assert tactic1.id in ids
    assert tactic2.id in ids

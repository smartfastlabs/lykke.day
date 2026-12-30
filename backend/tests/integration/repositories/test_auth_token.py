"""Integration tests for AuthTokenRepository."""

from uuid import uuid4

import pytest

from lykke.core.exceptions import NotFoundError
from lykke.domain.entities import AuthTokenEntity


@pytest.mark.asyncio
async def test_get(auth_token_repo):
    """Test getting an auth token by ID."""
    auth_token = AuthTokenEntity(
        id=uuid4(),
        platform="google",
        token="test_token",
        refresh_token="refresh_token",
    )
    await auth_token_repo.put(auth_token)

    result = await auth_token_repo.get(auth_token.id)

    assert result.id == auth_token.id
    assert result.platform == "google"
    assert result.token == "test_token"


@pytest.mark.asyncio
async def test_get_not_found(auth_token_repo):
    """Test getting a non-existent auth token raises NotFoundError."""
    with pytest.raises(NotFoundError):
        await auth_token_repo.get(uuid4())


@pytest.mark.asyncio
async def test_put(auth_token_repo):
    """Test creating a new auth token."""
    auth_token = AuthTokenEntity(
        id=uuid4(),
        platform="google",
        token="new_token",
    )

    result = await auth_token_repo.put(auth_token)

    assert result.token == "new_token"
    assert result.platform == "google"


@pytest.mark.asyncio
async def test_all(auth_token_repo):
    """Test getting all auth tokens."""
    token1 = AuthTokenEntity(
        id=uuid4(),
        platform="google",
        token="token1",
    )
    token2 = AuthTokenEntity(
        id=uuid4(),
        platform="notion",
        token="token2",
    )
    await auth_token_repo.put(token1)
    await auth_token_repo.put(token2)

    all_tokens = await auth_token_repo.all()

    token_ids = [t.id for t in all_tokens]
    assert token1.id in token_ids
    assert token2.id in token_ids

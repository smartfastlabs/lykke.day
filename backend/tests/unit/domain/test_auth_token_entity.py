"""Unit tests for AuthTokenEntity."""

from datetime import UTC, datetime
from uuid import uuid4

from lykke.core.utils.domain_event_serialization import serialize_domain_event
from lykke.domain.entities import AuthTokenEntity


def test_renew_keeps_the_identity_and_keeps_secrets_out_of_the_event() -> None:
    user_id = uuid4()
    old = AuthTokenEntity(
        user_id=user_id,
        platform="google",
        token="old",
        created_at=datetime(2025, 1, 1, tzinfo=UTC),
    )
    granted = AuthTokenEntity(
        user_id=user_id, platform="google", token="new", refresh_token="refresh"
    )

    renewed = old.renew(granted)

    assert (renewed.id, renewed.created_at) == (old.id, old.created_at)
    assert (renewed.token, renewed.refresh_token) == ("new", "refresh")
    [event] = renewed.collect_events()
    sent = str(serialize_domain_event(event))
    assert "'new'" not in sent
    assert "'refresh'" not in sent

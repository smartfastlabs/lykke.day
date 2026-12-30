"""Unit tests for DeviceSessionEntity."""

from datetime import UTC, datetime, timedelta

import pytest

from lykke.core.exceptions import DomainError
from lykke.domain.entities import DeviceSessionEntity
from lykke.domain.events.device_session_events import DeviceSessionSeenEvent

NOW = datetime(2026, 1, 1, tzinfo=UTC)


def _session(last_seen_at: datetime = NOW) -> DeviceSessionEntity:
    return DeviceSessionEntity(
        token_hash="hash", name="iPhone", last_seen_at=last_seen_at
    )


@pytest.mark.parametrize(
    ("unused_for", "expired"), [(timedelta(days=89), False), (timedelta(days=90), True)]
)
def test_expires_when_unused(unused_for: timedelta, expired: bool) -> None:
    assert _session(NOW - unused_for).is_expired(NOW) is expired


def test_mark_seen_is_due_after_an_hour_and_stays_quiet() -> None:
    session = _session()
    assert not session.needs_seen_update(NOW + timedelta(minutes=59))
    later = NOW + timedelta(minutes=61)
    assert session.needs_seen_update(later)

    seen = session.mark_seen(later)

    assert seen.last_seen_at == later
    [event] = seen.collect_events()
    assert isinstance(event, DeviceSessionSeenEvent)
    assert not event.is_broadcast


def test_rename_needs_something_to_call_it() -> None:
    assert _session().rename("  Kitchen tablet ").name == "Kitchen tablet"

    with pytest.raises(DomainError):
        _session().rename("  ")


def test_repr_hides_the_token_hash() -> None:
    assert "hash" not in repr(_session())

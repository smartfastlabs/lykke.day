"""Calendars stay up to date by asking Google what changed, without webhooks."""

from collections.abc import Iterator
from datetime import UTC, datetime, timedelta

import pytest
import pytest_asyncio
from google.auth.exceptions import RefreshError
from sqlalchemy import delete

from lykke.application.commands.calendar import (
    SyncAllCalendarsCommand,
    SyncAllCalendarsHandler,
    SyncCalendarCommand,
    SyncCalendarHandler,
)
from lykke.application.events import domain_event_signal
from lykke.core.exceptions import ConflictError
from lykke.domain.entities import AuthTokenEntity, CalendarEntity
from lykke.domain.events.calendar_entry_events import CalendarEntryUpdatedEvent
from lykke.domain.value_objects import CalendarSyncError, UserSettings
from lykke.infrastructure.database.tables import (
    calendar_entries_tbl,
    calendar_entry_series_tbl,
    calendars_tbl,
)
from lykke.infrastructure.database.utils import get_write_engine
from lykke.infrastructure.gateways import (
    InMemoryLockGateway,
    InMemoryPubSubGateway,
    google,
)
from lykke.infrastructure.repositories import CalendarEntrySeriesRepository
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.handler_factory import CommandHandlerFactory
from tests.support.fake_google_calendar import FakeGoogleCalendar, http_error

TOMORROW = (datetime.now(UTC) + timedelta(days=1)).replace(microsecond=0)


class RecordingPubSub(InMemoryPubSubGateway):
    """Remembers everything that would have been sent to open apps."""

    def __init__(self) -> None:
        super().__init__()
        self.sent: list[object] = []

    async def append(self, stream, message) -> str:
        self.sent.append(message)
        return await super().append(stream, message)


class Setup:
    """The owner's calendar, a fake Google, and ways to sync the two."""

    def __init__(self, calendar, calendar_repo, entry_repo, series_repo) -> None:
        self.google = FakeGoogleCalendar()
        self.pubsub = RecordingPubSub()
        self.calendar_id = calendar.id
        self.calendar_repo = calendar_repo
        self.entry_repo = entry_repo
        self.series_repo = series_repo
        self.handlers = CommandHandlerFactory(
            user_settings=UserSettings(),
            ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
            uow_factory=SqlAlchemyUnitOfWorkFactory(pubsub_gateway=self.pubsub),
        )

    async def sync(self, *, full: bool = False) -> CalendarEntity:
        return await self.handlers.create(SyncCalendarHandler).handle(
            SyncCalendarCommand(calendar_id=self.calendar_id, full=full)
        )

    async def poll(self, max_age: timedelta | None = None) -> None:
        await self.handlers.create(SyncAllCalendarsHandler).handle(
            SyncAllCalendarsCommand(max_age=max_age)
        )

    async def calendar(self) -> CalendarEntity:
        return await self.calendar_repo.get(self.calendar_id)

    async def entries(self) -> dict[str, datetime]:
        return {e.platform_id: e.starts_at for e in await self.entry_repo.all()}


@pytest_asyncio.fixture
async def setup(
    auth_token_repo,
    calendar_repo,
    calendar_entry_repo,
    monkeypatch,
):
    # IDs are derived from Google's, so rows left by another test would be the same rows.
    async with get_write_engine().begin() as conn:
        for table in (calendar_entries_tbl, calendar_entry_series_tbl):
            await conn.execute(delete(table).where(table.c.platform == "google"))
        await conn.execute(
            delete(calendars_tbl).where(calendars_tbl.c.platform_id == "me@example.com")
        )

    token = await auth_token_repo.put(
        AuthTokenEntity(platform="google", token="t")
    )
    calendar = await calendar_repo.put(
        CalendarEntity(
            name="Me",
            platform="google",
            platform_id="me@example.com",
            auth_token_id=token.id,
            sync_enabled=True,
        )
    )
    setup = Setup(
        calendar,
        calendar_repo,
        calendar_entry_repo,
        CalendarEntrySeriesRepository(),
    )
    monkeypatch.setattr(google, "build", lambda *_args, **_kwargs: setup.google)
    return setup


@pytest.mark.asyncio
async def test_picks_up_new_changed_and_cancelled_events(setup) -> None:
    setup.google.add("dentist", "Dentist", TOMORROW)
    setup.google.add("lunch", "Lunch", TOMORROW)
    await setup.sync()
    assert await setup.entries() == {"dentist": TOMORROW, "lunch": TOMORROW}

    later = TOMORROW + timedelta(hours=3)
    setup.google.move("dentist", later)
    setup.google.cancel("lunch")
    setup.google.add("gym", "Gym", TOMORROW)
    await setup.sync()

    assert await setup.entries() == {"dentist": later, "gym": TOMORROW}
    assert setup.google.list_calls[-1]["syncToken"] == "2"


@pytest.mark.asyncio
async def test_cancelling_one_occurrence_keeps_the_others(setup) -> None:
    setup.google.add_weekly("standup", "Standup", TOMORROW, count=3)
    await setup.sync()
    first, second, third = sorted(await setup.entries())

    setup.google.cancel(second)
    await setup.sync()

    assert sorted(await setup.entries()) == [first, third]
    [series] = await setup.series_repo.all()
    assert series.name == "Standup"
    assert series.deleted_at is None
    assert series.recurrence == ["RRULE:FREQ=WEEKLY"]


@pytest.mark.asyncio
async def test_moving_one_occurrence_leaves_the_others(setup) -> None:
    setup.google.add_weekly("standup", "Standup", TOMORROW, count=3)
    await setup.sync()
    before = await setup.entries()
    second = sorted(before)[1]

    moved_to = before[second] + timedelta(days=1)
    setup.google.move(second, moved_to)
    await setup.sync()

    assert await setup.entries() == {**before, second: moved_to}


@pytest.fixture
def updates() -> Iterator[list[CalendarEntryUpdatedEvent]]:
    """Every update to an entry that is worth a notification."""
    updates: list[CalendarEntryUpdatedEvent] = []

    async def record(_sender, *, event, **_) -> None:
        if isinstance(event, CalendarEntryUpdatedEvent):
            updates.append(event)

    with domain_event_signal.connected_to(record):
        yield updates


@pytest.mark.asyncio
@pytest.mark.parametrize("moved", [0, 3, 5])
@pytest.mark.parametrize(
    "change",
    [
        {"name": "Daily"},
        {"rule": "RRULE:FREQ=WEEKLY;BYDAY=MO,WE,FR"},
        {"duration": timedelta(minutes=30)},
    ],
)
async def test_changing_a_series_is_one_update(setup, updates, moved, change) -> None:
    """However many of its occurrences were moved before."""
    setup.google.add_weekly("standup", "Standup", TOMORROW, count=5)
    await setup.sync()
    for occurrence, starts_at in sorted((await setup.entries()).items())[:moved]:
        setup.google.move(occurrence, starts_at + timedelta(hours=2))
    await setup.sync()
    assert len(updates) == moved
    updates.clear()

    setup.google.change_series("standup", **change)
    await setup.sync()

    assert len(updates) == 1


@pytest.mark.asyncio
async def test_moving_an_occurrence_is_an_update_when_its_series_changes_too(
    setup, updates
) -> None:
    setup.google.add_weekly("standup", "Standup", TOMORROW, count=5)
    await setup.sync()

    setup.google.change_series("standup", name="Daily")
    setup.google.move(
        setup.google.occurrence_id("standup", TOMORROW), TOMORROW + timedelta(hours=2)
    )
    await setup.sync()

    assert len(updates) == 2


@pytest.mark.asyncio
async def test_cancelling_a_series_removes_what_is_left_of_it(setup) -> None:
    setup.google.add_weekly("standup", "Standup", TOMORROW, count=3)
    await setup.sync()

    setup.google.cancel_series("standup")
    await setup.sync()

    assert await setup.entries() == {}
    [series] = await setup.series_repo.all()
    assert series.deleted_at is not None


@pytest.mark.asyncio
@pytest.mark.parametrize("full", [False, True])
async def test_an_event_that_starts_repeating_can_still_be_moved_and_cancelled(
    setup, full: bool
) -> None:
    setup.google.add("dentist", "Dentist", TOMORROW)
    await setup.sync()
    [before] = await setup.entry_repo.all()

    setup.google.repeat_weekly("dentist", count=2)
    await setup.sync(full=full)
    first = setup.google.occurrence_id("dentist", TOMORROW)
    second = setup.google.occurrence_id("dentist", TOMORROW + timedelta(weeks=1))
    assert sorted(await setup.entries()) == [first, second]
    # Still the same entry, so what the owner said about it is kept.
    assert (await setup.entry_repo.get(before.id)).platform_id == first

    later = TOMORROW + timedelta(hours=3)
    setup.google.move(first, later)
    await setup.sync()
    assert (await setup.entries())[first] == later

    setup.google.cancel(first)
    await setup.sync()
    assert list(await setup.entries()) == [second]


@pytest.mark.asyncio
async def test_sends_nothing_to_apps_when_nothing_changed(setup) -> None:
    setup.google.add_weekly("standup", "Standup", TOMORROW, count=3)
    first = await setup.sync()
    assert setup.pubsub.sent
    setup.pubsub.sent.clear()

    await setup.sync()
    await setup.sync(full=True)

    assert setup.pubsub.sent == []
    assert (await setup.calendar()).last_sync_at > first.last_sync_at


@pytest.mark.asyncio
async def test_reads_everything_when_google_forgot_the_sync_token(setup) -> None:
    setup.google.add("dentist", "Dentist", TOMORROW)
    setup.google.add("lunch", "Lunch", TOMORROW)
    await setup.sync()

    setup.google.forget("lunch")
    setup.google.add("gym", "Gym", TOMORROW)
    setup.google.expired_tokens_before = 100
    calendar = await setup.sync()

    assert await setup.entries() == {"dentist": TOMORROW, "gym": TOMORROW}
    assert calendar.sync_error is None


@pytest.mark.asyncio
async def test_regularly_reads_everything_to_repair_missed_changes(setup) -> None:
    setup.google.add("dentist", "Dentist", TOMORROW)
    await setup.sync()
    setup.google.forget("dentist")

    await setup.sync()
    assert "dentist" in await setup.entries()

    calendar = await setup.calendar()
    await setup.calendar_repo.put(
        calendar.clone(last_full_sync_at=datetime.now(UTC) - timedelta(days=8))
    )
    await setup.sync()
    assert await setup.entries() == {}


@pytest.mark.asyncio
async def test_polls_only_when_due_and_catches_up_after_sleep(setup) -> None:
    await setup.poll()
    calls = len(setup.google.list_calls)
    assert calls

    await setup.poll()
    await setup.poll(max_age=timedelta(minutes=1))
    assert len(setup.google.list_calls) == calls

    calendar = await setup.calendar()
    assert timedelta(minutes=4) < calendar.next_sync_at - calendar.last_sync_at
    assert calendar.next_sync_at - calendar.last_sync_at < timedelta(minutes=5)
    await setup.calendar_repo.put(
        calendar.clone(next_sync_at=datetime.now(UTC) - timedelta(hours=9))
    )
    setup.google.add("dentist", "Dentist", TOMORROW)
    await setup.poll()
    assert "dentist" in await setup.entries()


@pytest.mark.asyncio
async def test_waits_longer_after_each_failure_and_recovers(setup) -> None:
    setup.google.add("dentist", "Dentist", TOMORROW)
    await setup.sync()
    setup.google.fail_with = http_error(503)

    waits = []
    for _ in range(5):
        calendar = await setup.sync()
        assert calendar.sync_error == CalendarSyncError.FAILED
        waits.append(round((calendar.next_sync_at - datetime.now(UTC)) / timedelta(minutes=1)))
    assert waits == [10, 20, 40, 60, 60]
    assert "dentist" in await setup.entries()

    # Opening the app doesn't hammer Google, but asking for a sync does try.
    setup.google.fail_with = None
    await setup.poll(max_age=timedelta(minutes=1))
    assert (await setup.calendar()).sync_error == CalendarSyncError.FAILED
    await setup.poll(max_age=timedelta(0))
    calendar = await setup.calendar()
    assert (calendar.sync_error, calendar.sync_failures) == (None, 0)


@pytest.mark.asyncio
async def test_asks_to_reconnect_when_google_rejects_the_sign_in(setup) -> None:
    setup.google.fail_with = RefreshError("revoked")

    calendar = await setup.sync()

    assert calendar.sync_error == CalendarSyncError.RECONNECT


@pytest.mark.asyncio
async def test_leaves_disabled_calendars_alone(setup) -> None:
    calendar = await setup.calendar()
    await setup.calendar_repo.put(calendar.clone(sync_enabled=False))

    await setup.sync()
    await setup.poll(max_age=timedelta(0))

    assert setup.google.list_calls == []


@pytest.mark.asyncio
async def test_syncs_do_not_overlap(setup) -> None:
    setup.google.add("dentist", "Dentist", TOMORROW)

    async with InMemoryLockGateway().hold("calendar-sync") as acquired:
        assert acquired
        for start in (setup.sync, setup.poll):
            with pytest.raises(ConflictError):
                await start()
    assert await setup.entries() == {}

    # Free again once the first one is done.
    await setup.poll()
    assert await setup.entries() == {"dentist": TOMORROW}

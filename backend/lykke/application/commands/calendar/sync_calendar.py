"""Command to sync calendar entries from external calendar providers."""

from collections import defaultdict
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta
from typing import Any
from uuid import UUID

from loguru import logger

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.gateways.google_protocol import GoogleCalendarGatewayProtocol
from lykke.application.gateways.lock_protocol import LockGatewayProtocol
from lykke.application.repositories import (
    AuthTokenRepositoryReadOnlyProtocol,
    CalendarEntryRepositoryReadOnlyProtocol,
    CalendarEntrySeriesRepositoryReadOnlyProtocol,
    CalendarRepositoryReadOnlyProtocol,
)
from lykke.application.unit_of_work import UnitOfWorkProtocol
from lykke.core.config import settings
from lykke.core.constants import (
    CALENDAR_DEFAULT_LOOKBACK,
    CALENDAR_FULL_SYNC_INTERVAL,
    CALENDAR_SYNC_LOOKBACK,
)
from lykke.core.exceptions import (
    ConflictError,
    NotFoundError,
    SyncTokenExpiredError,
    TokenExpiredError,
)
from lykke.domain import value_objects
from lykke.domain.entities import (
    AuthTokenEntity,
    CalendarEntity,
    CalendarEntryEntity,
    CalendarEntrySeriesEntity,
)
from lykke.domain.events.calendar_entry_series_events import (
    CalendarEntrySeriesUpdatedEvent,
)
from lykke.domain.value_objects.update import (
    CalendarEntrySeriesUpdateObject,
    CalendarEntryUpdateObject,
)

from .google_events import CalendarChanges, find_recurring_event_ids, read_changes

# Max lookahead for calendar events (1 year)
MAX_EVENT_LOOKAHEAD = timedelta(days=365)


def _interval() -> timedelta:
    return timedelta(minutes=settings.CALENDAR_SYNC_INTERVAL_MINUTES)


@asynccontextmanager
async def _only_sync(
    lock_gateway: LockGatewayProtocol, wait_seconds: float
) -> AsyncIterator[None]:
    """Keep two syncs from reading and writing the same calendars at once."""
    async with lock_gateway.hold(
        "calendar-sync", wait_seconds=wait_seconds
    ) as acquired:
        if not acquired:
            raise ConflictError("Your calendars are still syncing. Try again soon.")
        yield


def _follows_series(
    entry: CalendarEntryEntity,
    series: CalendarEntrySeriesEntity,
    changes: dict[str, Any],
) -> bool:
    """Check if an occurrence only changed because its whole series did."""
    if "starts_at" in changes or "status" in changes:
        return False
    if "name" in changes and entry.name != series.name:
        return False
    if "ends_at" in changes:
        return (
            entry.ends_at is not None
            and series.starts_at is not None
            and series.ends_at is not None
            and entry.ends_at - entry.starts_at == series.ends_at - series.starts_at
        )
    return True


@dataclass(frozen=True)
class SyncCalendarCommand(Command):
    """Command to sync a calendar."""

    calendar_id: UUID
    # Read everything again instead of only what changed.
    full: bool = False
    # How long to wait for a sync that is already running.
    wait_seconds: float = 0


@dataclass(frozen=True)
class _LoadedChanges:
    """What Google returned, and whether that was the whole calendar."""

    changes: CalendarChanges
    next_sync_token: str | None
    full: bool


class SyncCalendarHandler(BaseCommandHandler[SyncCalendarCommand, CalendarEntity]):
    """Syncs calendar entries from external provider."""

    google_gateway: GoogleCalendarGatewayProtocol
    lock_gateway: LockGatewayProtocol
    calendar_ro_repo: CalendarRepositoryReadOnlyProtocol
    auth_token_ro_repo: AuthTokenRepositoryReadOnlyProtocol
    calendar_entry_series_ro_repo: CalendarEntrySeriesRepositoryReadOnlyProtocol
    calendar_entry_ro_repo: CalendarEntryRepositoryReadOnlyProtocol

    async def handle(self, command: SyncCalendarCommand) -> CalendarEntity:
        """Sync one calendar.

        Raises:
            ConflictError: If another sync is running
        """
        async with _only_sync(self.lock_gateway, command.wait_seconds):
            return await self.sync(command.calendar_id, full=command.full)

    async def sync(self, calendar_id: UUID, *, full: bool) -> CalendarEntity:
        """Sync one calendar, for callers that already keep other syncs away.

        Failures are saved on the calendar rather than raised: they are shown next to it,
        and decide when to try again.
        """
        calendar = await self.calendar_ro_repo.get(calendar_id)
        if not calendar.can_sync or calendar.auth_token_id is None:
            return calendar

        now = datetime.now(UTC)
        full = (
            full
            or calendar.sync_token is None
            or calendar.last_full_sync_at is None
            or now - calendar.last_full_sync_at >= CALENDAR_FULL_SYNC_INTERVAL
        )
        try:
            # Ask Google before starting to save, so a slow answer doesn't hold up others.
            token = await self.auth_token_ro_repo.get(calendar.auth_token_id)
            loaded = await self._load_changes(calendar, token, now=now, full=full)
            async with self.new_uow() as uow:
                return await self._save_changes(calendar, loaded, uow, now=now)
        except TokenExpiredError:
            logger.warning(f"Google needs reconnecting for calendar {calendar.id}")
            error = value_objects.CalendarSyncError.RECONNECT
        except Exception as exc:  # pylint: disable=broad-except
            logger.exception(f"Failed to sync calendar {calendar.id}: {exc}")
            error = value_objects.CalendarSyncError.FAILED

        async with self.new_uow() as uow:
            calendar = await self.calendar_ro_repo.get(calendar.id)
            return uow.add(
                calendar.record_sync_failure(now=now, interval=_interval(), error=error)
            )

    async def _save_changes(
        self,
        calendar: CalendarEntity,
        loaded: _LoadedChanges,
        uow: UnitOfWorkProtocol,
        *,
        now: datetime,
    ) -> CalendarEntity:
        """Save what Google returned."""
        log_ctx = {"calendar_id": str(calendar.id)}

        max_date = datetime.now(UTC) + MAX_EVENT_LOOKAHEAD
        entries_to_upsert = [
            entry for entry in loaded.changes.entries if entry.starts_at <= max_date
        ]
        cancelled_platform_ids = list(loaded.changes.cancelled_platform_ids)
        current_time = datetime.now(UTC)
        if loaded.full:
            cancelled_platform_ids += await self._find_missing_platform_ids(
                calendar, entries_to_upsert, current_time, max_date
            )

        # Classify series-level vs instance-level:
        # - Google includes originalStartTime on *all* recurring instances (even normal ones).
        # - A "true" instance exception is when the instance deviates from the normal
        #   occurrence, which we approximate as original_starts_at != starts_at (moved).
        #
        # For notifications we want:
        # - one per true exception instance
        # - otherwise one representative per series
        entries_by_series: dict[UUID | None, list[CalendarEntryEntity]] = defaultdict(
            list
        )
        for entry in entries_to_upsert:
            entries_by_series[entry.calendar_entry_series_id].append(entry)

        def is_true_instance_exception(entry: CalendarEntryEntity) -> bool:
            if entry.calendar_entry_series_id is None:
                return False
            if entry.original_starts_at is None:
                return False
            return entry.original_starts_at != entry.starts_at

        series_with_non_exception: set[UUID] = {
            sid
            for sid, entries in entries_by_series.items()
            if sid is not None
            and any(not is_true_instance_exception(e) for e in entries)
        }
        # One representative per series for series-level changes: earliest non-exception.
        representative_entry_platform_ids: set[str] = set()
        for sid in series_with_non_exception:
            group = entries_by_series[sid]
            non_exceptions = [e for e in group if not is_true_instance_exception(e)]
            rep = min(
                non_exceptions if non_exceptions else group,
                key=lambda e: (e.starts_at, e.platform_id),
            )
            representative_entry_platform_ids.add(rep.platform_id)

        def should_emit_entry_notification(entry: CalendarEntryEntity) -> bool:
            """True instance exception => one per entry; else one per series."""
            if entry.calendar_entry_series_id is None:
                return True
            if is_true_instance_exception(entry):
                return True  # instance-level exception
            if entry.calendar_entry_series_id in series_with_non_exception:
                return entry.platform_id in representative_entry_platform_ids
            return True

        # One notification per series when deleting (used in both delete loops).
        series_delete_notification_emitted: set[UUID] = set()

        # Process series
        series_by_id: dict[UUID, CalendarEntrySeriesEntity] = {}
        series_changed_ids: set[UUID] = set()
        for series in loaded.changes.series:
            try:
                existing_series = await self.calendar_entry_series_ro_repo.get(series.id)
            except NotFoundError:
                series.create()
                uow.add(series)
                series_by_id[series.id] = series
                series_changed_ids.add(series.id)
            else:
                series_update_fields: dict[str, Any] = {}
                if existing_series.name != series.name:
                    series_update_fields["name"] = series.name
                if existing_series.event_category != series.event_category:
                    series_update_fields["event_category"] = series.event_category
                if existing_series.frequency != series.frequency:
                    series_update_fields["frequency"] = series.frequency
                if existing_series.recurrence != series.recurrence:
                    series_update_fields["recurrence"] = series.recurrence
                if existing_series.starts_at != series.starts_at:
                    series_update_fields["starts_at"] = series.starts_at
                if existing_series.ends_at != series.ends_at:
                    series_update_fields["ends_at"] = series.ends_at
                if existing_series.ical_uid != series.ical_uid:
                    series_update_fields["ical_uid"] = series.ical_uid

                if series_update_fields:
                    series_update_object = CalendarEntrySeriesUpdateObject(
                        **series_update_fields
                    )
                    updated_series = existing_series.apply_update(
                        series_update_object, CalendarEntrySeriesUpdatedEvent
                    )
                    uow.add(updated_series)
                    series_by_id[series.id] = updated_series
                    series_changed_ids.add(series.id)
                else:
                    series_by_id[series.id] = existing_series

        # Series whose only news is about moved occurrences, and was already told.
        follower_notification_emitted: set[UUID] = set()

        def should_emit_update_notification(
            entry: CalendarEntryEntity, changes: dict[str, Any]
        ) -> bool:
            """Like for new entries, but moved occurrences can also follow their series."""
            series = (
                series_by_id.get(entry.calendar_entry_series_id)
                if entry.calendar_entry_series_id in series_changed_ids
                else None
            )
            if (
                series is None
                or not is_true_instance_exception(entry)
                or not _follows_series(entry, series, changes)
            ):
                return should_emit_entry_notification(entry)
            if (
                series.id in series_with_non_exception
                or series.id in follower_notification_emitted
            ):
                return False
            follower_notification_emitted.add(series.id)
            return True

        # Preload existing entries to determine create vs update
        platform_ids_to_check = [entry.platform_id for entry in entries_to_upsert]
        existing_entries_map: dict[str, CalendarEntryEntity] = {}
        if platform_ids_to_check:
            existing_entries = await self.calendar_entry_ro_repo.search(
                value_objects.CalendarEntryQuery(platform_ids=platform_ids_to_check)
            )
            existing_entries_map = {
                entry.platform_id: entry for entry in existing_entries
            }

        # Process entries - create new or update existing
        upsert_platform_ids_by_series: dict[UUID, set[str]] = {}
        for entry in entries_to_upsert:
            if entry.calendar_entry_series_id:
                upsert_platform_ids_by_series.setdefault(
                    entry.calendar_entry_series_id, set()
                ).add(entry.platform_id)
            existing_entry = existing_entries_map.get(entry.platform_id)
            if existing_entry is None:
                # Single→series conversion: attach existing standalone entry if same event
                attached = False
                if entry.calendar_entry_series_id and entry.ical_uid:
                    candidates = await self.calendar_entry_ro_repo.search(
                        value_objects.CalendarEntryQuery(
                            calendar_id=calendar.id,
                            ical_uid=entry.ical_uid,
                            date=entry.date,
                        )
                    )
                    standalone_for_attach = [
                        e
                        for e in candidates
                        if e.calendar_entry_series_id is None
                        and e.starts_at == entry.starts_at
                    ]
                    if standalone_for_attach:
                        to_attach = standalone_for_attach[0]
                        attach_update = CalendarEntryUpdateObject(
                            calendar_entry_series_id=entry.calendar_entry_series_id,
                            recurring_platform_id=entry.recurring_platform_id,
                            ical_uid=entry.ical_uid,
                        )
                        updated_attached = to_attach.apply_calendar_entry_update_silently(
                            attach_update
                        )
                        uow.add(updated_attached)
                        upsert_platform_ids_by_series.setdefault(
                            entry.calendar_entry_series_id, set()
                        ).add(to_attach.platform_id)
                        attached = True
                        logger.info(
                            "Single→series attach: linked standalone entry to series",
                            **log_ctx,
                            entry_id=str(to_attach.id),
                            series_id=str(entry.calendar_entry_series_id),
                        )
                if not attached:
                    # New entry - create it
                    if should_emit_entry_notification(entry):
                        entry.create()
                    else:
                        entry.create_silently()
                    uow.add(entry)
            else:
                # Existing entry - check if changed and update if needed
                # Build update object with changed fields
                entry_update_fields: dict[str, Any] = {}
                if existing_entry.name != entry.name:
                    entry_update_fields["name"] = entry.name
                if existing_entry.status != entry.status:
                    entry_update_fields["status"] = entry.status
                if existing_entry.starts_at != entry.starts_at:
                    entry_update_fields["starts_at"] = entry.starts_at
                if existing_entry.ends_at != entry.ends_at:
                    entry_update_fields["ends_at"] = entry.ends_at
                if existing_entry.frequency != entry.frequency:
                    entry_update_fields["frequency"] = entry.frequency
                if existing_entry.category != entry.category:
                    entry_update_fields["category"] = entry.category
                if (
                    existing_entry.calendar_entry_series_id
                    != entry.calendar_entry_series_id
                ):
                    entry_update_fields["calendar_entry_series_id"] = (
                        entry.calendar_entry_series_id
                    )
                if existing_entry.ical_uid != entry.ical_uid:
                    entry_update_fields["ical_uid"] = entry.ical_uid
                if existing_entry.original_starts_at != entry.original_starts_at:
                    entry_update_fields["original_starts_at"] = entry.original_starts_at
                if existing_entry.recurring_platform_id != entry.recurring_platform_id:
                    entry_update_fields["recurring_platform_id"] = (
                        entry.recurring_platform_id
                    )

                # Only update if there are changes
                if entry_update_fields:
                    entry_update_object = CalendarEntryUpdateObject(
                        **entry_update_fields
                    )
                    if should_emit_update_notification(entry, entry_update_fields):
                        updated_entry = existing_entry.apply_calendar_entry_update(
                            entry_update_object
                        )
                    else:
                        updated_entry = (
                            existing_entry.apply_calendar_entry_update_silently(
                                entry_update_object
                            )
                        )
                    uow.add(updated_entry)
                # If no changes, skip (entry already exists and is up to date)

        # Apply series updates to all associated entries (one notification per series when cascading).
        cascade_notification_emitted: set[UUID] = set()
        if series_changed_ids:
            for series_id in series_changed_ids:
                series_for_update = series_by_id.get(series_id)
                if series_for_update is None:
                    continue
                series_entries = await self.calendar_entry_ro_repo.search(
                    value_objects.CalendarEntryQuery(calendar_entry_series_id=series_id)
                )
                # Sort so we have a deterministic representative (earliest by starts_at)
                series_entries_sorted = sorted(
                    series_entries, key=lambda e: (e.starts_at, e.platform_id)
                )
                for entry in series_entries_sorted:
                    cascade_update_fields: dict[str, Any] = {}
                    if entry.name != series_for_update.name:
                        cascade_update_fields["name"] = series_for_update.name
                    if entry.category != series_for_update.event_category:
                        cascade_update_fields["category"] = (
                            series_for_update.event_category
                        )
                    if entry.frequency != series_for_update.frequency:
                        cascade_update_fields["frequency"] = series_for_update.frequency

                    if cascade_update_fields:
                        cascade_update_object = CalendarEntryUpdateObject(
                            **cascade_update_fields
                        )
                        # Emit only when no entries for this series were in the batch (so we did not already emit in Process entries).
                        had_entries_in_batch = (
                            len(entries_by_series.get(series_id, [])) > 0
                        )
                        emit_cascade = (
                            series_id not in cascade_notification_emitted
                            and not had_entries_in_batch
                        )
                        if emit_cascade:
                            cascade_notification_emitted.add(series_id)
                        if emit_cascade:
                            updated_entry = entry.apply_calendar_entry_update(
                                cascade_update_object
                            )
                        else:
                            updated_entry = entry.apply_calendar_entry_update_silently(
                                cascade_update_object
                            )
                        uow.add(updated_entry)

        # Delete entries - use per-entry delete() instead of bulk delete
        # to ensure delete events are emitted
        deleted_platform_ids: set[str] = set()
        deleted_entry_ids: set[UUID] = set()
        # Only the provider can say a whole series is gone. Deleting one occurrence doesn't
        # mean that.
        series_ids_with_deletions = loaded.changes.cancelled_series_ids
        if cancelled_platform_ids:
            # Fetch entries to delete so we can call delete() on them
            entries_to_delete = await self.calendar_entry_ro_repo.search(
                value_objects.CalendarEntryQuery(platform_ids=cancelled_platform_ids)
            )
            deleted_platform_ids = {entry.platform_id for entry in entries_to_delete}
            deleted_entry_ids = {entry.id for entry in entries_to_delete}
            for entry in entries_to_delete:
                if entry.starts_at < current_time:
                    continue
                entry_series_id = entry.calendar_entry_series_id
                emit = entry_series_id is None or (
                    entry_series_id not in series_delete_notification_emitted
                )
                if emit and entry_series_id is not None:
                    series_delete_notification_emitted.add(entry_series_id)
                if emit:
                    entry.delete()
                else:
                    entry.delete_silently()
                uow.add(entry)

        # If an entire series was removed, delete future entries and end the series
        if series_ids_with_deletions:
            logger.info(
                "Calendar sync applying series tombstones",
                **log_ctx,
                series_ids_with_deletions=[str(s) for s in series_ids_with_deletions],
            )
            for series_id in series_ids_with_deletions:
                existing_series_entries = await self.calendar_entry_ro_repo.search(
                    value_objects.CalendarEntryQuery(calendar_entry_series_id=series_id)
                )
                future_entries = [
                    entry
                    for entry in existing_series_entries
                    if entry.starts_at >= current_time
                    and entry.platform_id not in deleted_platform_ids
                    and entry.platform_id
                    not in upsert_platform_ids_by_series.get(series_id, set())
                ]

                # Delete any future entries for the series not already marked (one notification per series).
                for entry in future_entries:
                    if entry.id in deleted_entry_ids:
                        continue
                    emit = series_id not in series_delete_notification_emitted
                    if emit:
                        series_delete_notification_emitted.add(series_id)
                    if emit:
                        entry.delete()
                    else:
                        entry.delete_silently()
                    uow.add(entry)

                # End the series itself to avoid FK violations
                series_for_delete = series_by_id.get(series_id)
                if series_for_delete is None:
                    try:
                        series_for_delete = await self.calendar_entry_series_ro_repo.get(
                            series_id
                        )
                    except NotFoundError:
                        series_for_delete = None
                if series_for_delete is not None:
                    series_end_update_fields: dict[str, Any] = {}
                    if series_for_delete.ends_at is None or (
                        series_for_delete.ends_at > current_time
                    ):
                        series_end_update_fields["ends_at"] = current_time
                    if series_for_delete.recurrence:
                        series_end_update_fields["recurrence"] = []
                    # Tombstone the series so we know it was deleted (keep past entries for history)
                    series_end_update_fields["deleted_at"] = current_time

                    if series_end_update_fields:
                        series_update_object = CalendarEntrySeriesUpdateObject(
                            **series_end_update_fields
                        )
                        updated_series = series_for_delete.apply_update(
                            series_update_object, CalendarEntrySeriesUpdatedEvent
                        )
                        uow.add(updated_series)

        # Loading can take a while. Don't undo a change made in the meantime.
        calendar = await self.calendar_ro_repo.get(calendar.id)
        return uow.add(
            calendar.record_sync(
                now=now,
                interval=_interval(),
                sync_token=loaded.next_sync_token,
                full=loaded.full,
            )
        )

    async def _find_missing_platform_ids(
        self,
        calendar: CalendarEntity,
        fetched: list[CalendarEntryEntity],
        start: datetime,
        end: datetime,
    ) -> list[str]:
        """Find upcoming entries that a full read of the calendar didn't return."""
        fetched_ids = {entry.platform_id for entry in fetched}
        stored = await self.calendar_entry_ro_repo.search(
            value_objects.CalendarEntryQuery(calendar_id=calendar.id)
        )
        return [
            entry.platform_id
            for entry in stored
            if start <= entry.starts_at <= end and entry.platform_id not in fetched_ids
        ]

    async def _load_changes(
        self,
        calendar: CalendarEntity,
        token: AuthTokenEntity,
        *,
        now: datetime,
        full: bool,
    ) -> _LoadedChanges:
        """Ask Google what changed, or for the whole calendar."""
        if calendar.platform != "google":
            raise NotImplementedError(
                f"Sync not implemented for platform {calendar.platform}"
            )

        since = now - CALENDAR_DEFAULT_LOOKBACK
        if calendar.last_sync_at:
            since = min(since, calendar.last_sync_at - CALENDAR_SYNC_LOOKBACK)
        try:
            changes = await self.google_gateway.load_changes(
                calendar,
                token,
                since=since,
                sync_token=None if full else calendar.sync_token,
            )
        except SyncTokenExpiredError:
            logger.info("Sync token expired, performing full sync")
            full = True
            changes = await self.google_gateway.load_changes(
                calendar, token, since=since, sync_token=None
            )

        recurring_events = await self.google_gateway.load_events(
            calendar, token, find_recurring_event_ids(changes.events)
        )
        loaded = _LoadedChanges(
            changes=read_changes(
                calendar,
                changes,
                recurring_events,
                day_clock=self.settings.day_clock,
            ),
            next_sync_token=changes.next_sync_token,
            full=full,
        )
        logger.info(
            f"Google returned {len(loaded.changes.entries)} entries, "
            f"{len(loaded.changes.cancelled_platform_ids)} cancelled entries and "
            f"{len(loaded.changes.series)} series for calendar {calendar.id}"
        )
        return loaded


@dataclass(frozen=True)
class SyncAllCalendarsCommand(Command):
    """Command to sync calendars. By default, only those whose turn it is."""

    # Also sync calendars that were last checked longer ago than this.
    max_age: timedelta | None = None
    # Read everything again instead of only what changed.
    full: bool = False
    # How long to wait for a sync that is already running.
    wait_seconds: float = 0


class SyncAllCalendarsHandler(
    BaseCommandHandler[SyncAllCalendarsCommand, list[CalendarEntity]]
):
    """Syncs the user's calendars, each on its own so one failing doesn't stop others."""

    sync_calendar_handler: SyncCalendarHandler
    lock_gateway: LockGatewayProtocol
    calendar_ro_repo: CalendarRepositoryReadOnlyProtocol

    async def handle(self, command: SyncAllCalendarsCommand) -> list[CalendarEntity]:
        """Sync what is due, and return every calendar.

        Raises:
            ConflictError: If another sync is running
        """
        async with _only_sync(self.lock_gateway, command.wait_seconds):
            return await self._sync_due(command)

    async def _sync_due(self, command: SyncAllCalendarsCommand) -> list[CalendarEntity]:
        now = datetime.now(UTC)
        # Asked for right now, so don't wait for a retry either.
        force = command.full or command.max_age == timedelta(0)
        calendars = []
        for calendar in await self.calendar_ro_repo.all():
            if calendar.can_sync and (
                force or calendar.is_sync_due(now, command.max_age)
            ):
                calendar = await self.sync_calendar_handler.sync(
                    calendar.id, full=command.full
                )
            calendars.append(calendar)
        return calendars

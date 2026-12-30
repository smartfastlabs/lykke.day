"""Command to evaluate deterministic calendar entry reminders."""

from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from uuid import NAMESPACE_DNS, uuid5

from loguru import logger

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.commands.push_subscription import (
    SendPushNotificationCommand,
    SendPushNotificationHandler,
)
from lykke.application.notifications import (
    build_notification_payload_for_calendar_entry_reminder,
    format_calendar_entry_time,
    format_calendar_entry_when,
    pick_calendar_entry_message_template,
)
from lykke.application.repositories import (
    CalendarEntryRepositoryReadOnlyProtocol,
    DayRepositoryReadOnlyProtocol,
    PushNotificationRepositoryReadOnlyProtocol,
    PushSubscriptionRepositoryReadOnlyProtocol,
)
from lykke.application.utils.filters import filter_upcoming_calendar_entries
from lykke.core.exceptions import NotFoundError
from lykke.core.utils.dates import get_current_datetime, resolve_timezone
from lykke.core.utils.serialization import dataclass_to_json_dict
from lykke.domain import value_objects
from lykke.domain.entities import (
    CalendarEntryEntity,
    DayEntity,
    PushNotificationEntity,
)

EVALUATION_WINDOW = timedelta(minutes=1)


@dataclass(frozen=True)
class CalendarEntryNotificationCommand(Command):
    """Command to evaluate calendar entry reminders."""

    triggered_by: str | None = None


class CalendarEntryNotificationHandler(
    BaseCommandHandler[CalendarEntryNotificationCommand, None]
):
    """Deterministically sends calendar entry reminders."""

    calendar_entry_ro_repo: CalendarEntryRepositoryReadOnlyProtocol
    day_ro_repo: DayRepositoryReadOnlyProtocol
    push_notification_ro_repo: PushNotificationRepositoryReadOnlyProtocol
    push_subscription_ro_repo: PushSubscriptionRepositoryReadOnlyProtocol
    send_push_notification_handler: SendPushNotificationHandler

    async def handle(self, command: CalendarEntryNotificationCommand) -> None:
        _ = command.triggered_by
        reminders = self.user_settings.calendar_entry_notification_settings
        if not reminders.enabled or not reminders.rules:
            return

        rules = [
            rule
            for rule in reminders.rules
            if isinstance(rule, value_objects.CalendarEntryNotificationRule)
        ]
        if not rules:
            logger.debug(f"No calendar entry notification rules found")
            return

        max_minutes = max(rule.minutes_before for rule in rules)
        look_ahead = timedelta(minutes=max_minutes) + EVALUATION_WINDOW
        entries = await self._load_calendar_entries(look_ahead)
        upcoming = filter_upcoming_calendar_entries(entries, look_ahead)
        now = get_current_datetime()
        logger.debug(
            f"max_minutes: {max_minutes}, look_ahead: {look_ahead}, upcoming: {len(upcoming)} entries: {len(entries)}",
        )

        for entry in upcoming:
            await self._maybe_send_for_entry(entry, rules, now)

    async def _load_calendar_entries(
        self, look_ahead: timedelta
    ) -> list[CalendarEntryEntity]:
        """Get what's on every day from today until as far ahead as rules go."""
        day_clock = self.user_settings.day_clock
        today = day_clock.today()
        last_day = day_clock.date_of(get_current_datetime() + look_ahead)
        entries: list[CalendarEntryEntity] = []
        for days in range((last_day - today).days + 1):
            day_date = today + timedelta(days=days)
            entries.extend(
                await self.calendar_entry_ro_repo.search(
                    value_objects.CalendarEntryQuery(date=day_date)
                )
            )
        return entries

    async def _maybe_send_for_entry(
        self,
        entry: CalendarEntryEntity,
        rules: list[value_objects.CalendarEntryNotificationRule],
        now: datetime,
    ) -> None:
        if value_objects.CalendarEntryAttendanceStatus.blocks_notifications(
            entry.attendance_status
        ):
            logger.debug(
                f"Skipping calendar entry `{entry.name}` due to attendance_status={entry.attendance_status}"
            )
            return

        # Those would go off around midnight.
        if entry.is_all_day(self.user_settings.day_clock):
            logger.debug(f"Skipping calendar entry `{entry.name}`; it takes all day")
            return

        for rule in rules:
            scheduled_for = entry.starts_at - timedelta(minutes=rule.minutes_before)
            if not self._within_window(now, scheduled_for):
                logger.debug(
                    f"Skipping calendar entry `{entry.name}` because it's not within the window: {scheduled_for} is not within {now} + {EVALUATION_WINDOW}"
                )
                continue
            triggered_by = self._build_triggered_by(entry, rule)
            logger.debug(
                f"Evaluating calendar entry `{entry.name}` with rule {rule.channel.value}: {scheduled_for} is within {now} + {EVALUATION_WINDOW}"
            )
            await self._handle_rule(entry, rule, scheduled_for, triggered_by)

    async def _handle_rule(
        self,
        entry: CalendarEntryEntity,
        rule: value_objects.CalendarEntryNotificationRule,
        scheduled_for: datetime,
        triggered_by: str,
    ) -> None:
        if rule.channel == value_objects.CalendarEntryNotificationChannel.PUSH:
            await self._send_push(entry, rule, scheduled_for, triggered_by)
            return
        if rule.channel == value_objects.CalendarEntryNotificationChannel.KIOSK_ALARM:
            await self._ring_alarm(entry, rule, scheduled_for)

    async def _send_push(
        self,
        entry: CalendarEntryEntity,
        rule: value_objects.CalendarEntryNotificationRule,
        scheduled_for: datetime,
        triggered_by: str,
    ) -> None:
        if await self._has_recent_push(triggered_by, scheduled_for):
            return

        message = self._build_message(
            entry, rule, self.user_settings.timezone, triggered_by
        )
        payload = build_notification_payload_for_calendar_entry_reminder(
            entry,
            message,
            minutes_before=rule.minutes_before,
            scheduled_for=scheduled_for,
        )
        message_hash = hashlib.sha256(message.encode("utf-8")).hexdigest()
        referenced_entities = [
            value_objects.LLMReferencedEntitySnapshot(
                entity_type="calendar_entry",
                entity_id=entry.id,
            )
        ]

        subscriptions = await self.push_subscription_ro_repo.all()
        if not subscriptions:
            await self._record_skipped_push(
                payload=payload,
                message=message,
                message_hash=message_hash,
                triggered_by=triggered_by,
                referenced_entities=referenced_entities,
            )
            return

        await self.send_push_notification_handler.handle(
            SendPushNotificationCommand(
                subscriptions=subscriptions,
                content=payload,
                message=message,
                message_hash=message_hash,
                triggered_by=triggered_by,
                referenced_entities=referenced_entities,
            )
        )

    async def _record_skipped_push(
        self,
        *,
        payload: value_objects.NotificationPayload,
        message: str,
        message_hash: str,
        triggered_by: str,
        referenced_entities: list[value_objects.LLMReferencedEntitySnapshot],
    ) -> None:
        content_dict = dataclass_to_json_dict(payload)
        filtered_content = {k: v for k, v in content_dict.items() if v is not None}
        content_str = json.dumps(filtered_content)
        async with self.new_uow() as uow:
            notification = PushNotificationEntity(
                date=self.user_settings.day_clock.today(),
                push_subscription_ids=[],
                content=content_str,
                status="skipped",
                error_message="no_subscriptions",
                message=message,
                message_hash=message_hash,
                triggered_by=triggered_by,
                referenced_entities=referenced_entities,
            )
            await uow.create(notification)

    async def _ring_alarm(
        self,
        entry: CalendarEntryEntity,
        rule: value_objects.CalendarEntryNotificationRule,
        scheduled_for: datetime,
    ) -> None:
        """Ring an alarm on every device where Lykke is open."""
        alarm_id = uuid5(
            NAMESPACE_DNS,
            f"{entry.id}:{entry.starts_at.isoformat()}:{rule.minutes_before}:{rule.channel.value}",
        )
        day_id = DayEntity.id_from_date(
            self.user_settings.day_clock.date_of(scheduled_for)
        )
        try:
            day = await self.day_ro_repo.get(day_id)
        except NotFoundError:
            logger.debug(f"Skipping alarm; day {day_id} not found")
            return

        if any(alarm.id == alarm_id for alarm in day.alarms):
            return

        # As one of the day's own alarms, it can be snoozed and cancelled like the others,
        # and a device that opens the app a bit later still sees it.
        day.add_alarm(
            value_objects.Alarm(
                id=alarm_id,
                name=f"Calendar reminder: {entry.name}",
                time=scheduled_for.astimezone(
                    resolve_timezone(self.user_settings.timezone)
                ).time(),
                datetime=scheduled_for,
                type=value_objects.AlarmType.KIOSK,
            )
        )
        day.update_alarm_status(alarm_id, value_objects.AlarmStatus.TRIGGERED)
        async with self.new_uow() as uow:
            uow.add(day)

    async def _has_recent_push(
        self, triggered_by: str, scheduled_for: datetime
    ) -> bool:
        window_start = scheduled_for - EVALUATION_WINDOW
        existing = await self.push_notification_ro_repo.search(
            value_objects.PushNotificationQuery(
                triggered_by=triggered_by,
                sent_after=window_start,
            )
        )
        return bool(existing)

    @staticmethod
    def _within_window(now: datetime, target: datetime) -> bool:
        return target <= now < target + EVALUATION_WINDOW

    def _build_triggered_by(
        self,
        entry: CalendarEntryEntity,
        rule: value_objects.CalendarEntryNotificationRule,
    ) -> str:
        return (
            f"calendar_entry_reminder:{entry.id}:{entry.starts_at.isoformat()}:"
            f"{rule.channel.value}:{rule.minutes_before}"
        )

    def _build_message(
        self,
        entry: CalendarEntryEntity,
        rule: value_objects.CalendarEntryNotificationRule,
        timezone: str | None,
        triggered_by: str,
    ) -> str:
        local_time = format_calendar_entry_time(entry, timezone)
        when = format_calendar_entry_when(rule.minutes_before)
        template = pick_calendar_entry_message_template(rule.channel, triggered_by)
        return template.format(title=entry.name, time=local_time, when=when)

from collections.abc import Mapping
from dataclasses import dataclass, field, fields
from datetime import time
from enum import Enum
from typing import Any, cast

from lykke.core.utils.dates import DayClock

from .ai_chat import LLMProvider
from .base import BaseRequestObject, BaseValueObject
from .day import AlarmPreset


class CalendarEntryNotificationChannel(str, Enum):
    """Notification delivery channel for calendar entry reminders."""

    PUSH = "PUSH"
    KIOSK_ALARM = "KIOSK_ALARM"


@dataclass(kw_only=True)
class CalendarEntryNotificationRule(BaseValueObject):
    """Single reminder rule for calendar entries."""

    channel: CalendarEntryNotificationChannel
    minutes_before: int = 0

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "CalendarEntryNotificationRule":
        channel: CalendarEntryNotificationChannel | str | None = data.get("channel")
        if isinstance(channel, str):
            try:
                channel = CalendarEntryNotificationChannel(channel)
            except ValueError:
                channel = CalendarEntryNotificationChannel.PUSH
        if not isinstance(channel, CalendarEntryNotificationChannel):
            channel = CalendarEntryNotificationChannel.PUSH
        minutes_before = data.get("minutes_before", 0)
        try:
            minutes_before = int(minutes_before)
        except (TypeError, ValueError):
            minutes_before = 0
        if minutes_before < 0:
            minutes_before = 0
        return cls(
            channel=channel,
            minutes_before=minutes_before,
        )


def _default_calendar_entry_notification_rules() -> list[CalendarEntryNotificationRule]:
    return [
        CalendarEntryNotificationRule(
            channel=CalendarEntryNotificationChannel.PUSH,
            minutes_before=10,
        ),
        CalendarEntryNotificationRule(
            channel=CalendarEntryNotificationChannel.PUSH,
            minutes_before=5,
        ),
        CalendarEntryNotificationRule(
            channel=CalendarEntryNotificationChannel.KIOSK_ALARM,
            minutes_before=0,
        ),
    ]


@dataclass(kw_only=True)
class CalendarEntryNotificationSettings(BaseValueObject):
    """Settings for calendar entry reminder notifications."""

    enabled: bool = True
    rules: list[CalendarEntryNotificationRule] = field(
        default_factory=_default_calendar_entry_notification_rules
    )

    @classmethod
    def from_dict(
        cls, data: Mapping[str, Any] | None
    ) -> "CalendarEntryNotificationSettings":
        if data is None:
            return cls()
        enabled = data.get("enabled", True)
        raw_rules = data.get("rules", [])
        rules: list[CalendarEntryNotificationRule] = []
        if isinstance(raw_rules, list):
            for rule in raw_rules:
                if isinstance(rule, CalendarEntryNotificationRule):
                    rules.append(rule)
                elif hasattr(rule, "model_dump"):
                    rules.append(
                        CalendarEntryNotificationRule.from_dict(rule.model_dump())
                    )
                elif isinstance(rule, dict):
                    rules.append(CalendarEntryNotificationRule.from_dict(rule))
        return cls(enabled=bool(enabled), rules=rules)


@dataclass(kw_only=True)
class StatusSignalGoal(BaseValueObject):
    """Goal guidance for a status signal."""

    text: str = ""
    value: float | None = None

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> "StatusSignalGoal":
        if data is None:
            return cls()
        raw_text = data.get("text", "")
        text = raw_text.strip() if isinstance(raw_text, str) else ""
        raw_value = data.get("value")
        value: float | None = None
        if raw_value is not None:
            try:
                value = float(raw_value)
            except (TypeError, ValueError):
                value = None
        return cls(text=text, value=value)


@dataclass(kw_only=True)
class StatusSignal(BaseValueObject):
    """User-defined signal tracked in status check-ins."""

    name: str
    slug: str
    description: str = ""
    goal: StatusSignalGoal = field(default_factory=StatusSignalGoal)

    @staticmethod
    def _slugify(value: str) -> str:
        cleaned = value.strip().lower()
        slug_chars: list[str] = []
        prev_dash = False
        for char in cleaned:
            if char.isalnum():
                slug_chars.append(char)
                prev_dash = False
            elif not prev_dash:
                slug_chars.append("-")
                prev_dash = True
        slug = "".join(slug_chars).strip("-")
        return slug

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "StatusSignal | None":
        raw_name = data.get("name")
        if not isinstance(raw_name, str):
            return None
        name = raw_name.strip()
        if not name:
            return None
        raw_slug = data.get("slug")
        slug = raw_slug.strip() if isinstance(raw_slug, str) else ""
        slug = cls._slugify(slug or name)
        if not slug:
            return None
        raw_description = data.get("description", "")
        description = raw_description.strip() if isinstance(raw_description, str) else ""
        raw_goal = data.get("goal")
        goal: StatusSignalGoal
        if isinstance(raw_goal, StatusSignalGoal):
            goal = raw_goal
        elif isinstance(raw_goal, Mapping):
            goal = StatusSignalGoal.from_dict(raw_goal)
        else:
            goal = StatusSignalGoal()
        return cls(name=name, slug=slug, description=description, goal=goal)


def _default_status_signals() -> list[StatusSignal]:
    return [
        StatusSignal(
            name="Cravings",
            slug="cravings",
            description="Urge intensity and frequency.",
        ),
        StatusSignal(
            name="Depression",
            slug="depression",
            description="Low mood, hopelessness, and emotional heaviness.",
        ),
        StatusSignal(
            name="Anxiety",
            slug="anxiety",
            description="Stress, worry, and nervous system activation.",
        ),
        StatusSignal(
            name="Mood",
            slug="mood",
            description="Overall emotional tone for the day.",
        ),
        StatusSignal(
            name="Energy",
            slug="energy",
            description="Mental and physical energy availability.",
        ),
        StatusSignal(
            name="Focus",
            slug="focus",
            description="Attention quality and ability to stay on task.",
        ),
    ]


def _parse_time(value: Any) -> time | None:
    if value is None:
        return None
    if isinstance(value, time):
        return value
    if isinstance(value, str):
        try:
            return time.fromisoformat(value)
        except ValueError:
            return None
    return None


# A day that starts later would no longer be named after the date it's mostly on.
LATEST_DAY_START = time(12)


@dataclass(kw_only=True)
class UserSettings(BaseValueObject):
    """How Lykke works for the person using it."""

    name: str | None = None  # What Lykke calls them
    template_defaults: list[str] = field(default_factory=lambda: ["default"] * 7)
    llm_provider: LLMProvider | None = None  # LLM provider for smart notifications
    timezone: str | None = None
    # Before this, it's still yesterday. In the user's local timezone.
    day_starts_at: time = DayClock.day_starts_at
    base_personality_slug: str = "default"
    llm_personality_amendments: list[str] = field(default_factory=list)
    morning_overview_time: time | None = None  # HH:MM format in user's local timezone
    alarm_presets: list[AlarmPreset] = field(default_factory=list)
    calendar_entry_notification_settings: CalendarEntryNotificationSettings = field(
        default_factory=CalendarEntryNotificationSettings
    )
    status_signals: list[StatusSignal] = field(default_factory=_default_status_signals)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any] | None) -> "UserSettings":
        """Parse a settings mapping.

        This is the single canonical place for:
        - filtering unknown keys
        - normalizing nested fields (e.g. alarm_presets via __post_init__)
        """
        if data is None:
            return cls()

        allowed_keys = {field_info.name for field_info in fields(cls)}
        filtered = {k: v for k, v in data.items() if k in allowed_keys}
        if "morning_overview_time" in filtered:
            filtered["morning_overview_time"] = _parse_time(
                filtered["morning_overview_time"]
            )
        if "day_starts_at" in filtered:
            day_starts_at = _parse_time(filtered["day_starts_at"])
            if day_starts_at is None:
                raise ValueError("day_starts_at should look like 03:00")
            filtered["day_starts_at"] = day_starts_at
        return cls(**filtered)

    @property
    def day_clock(self) -> DayClock:
        """Get what tells which day a moment belongs to."""
        return DayClock(timezone=self.timezone, day_starts_at=self.day_starts_at)

    def __post_init__(self) -> None:
        if self.day_starts_at > LATEST_DAY_START:
            raise ValueError("day_starts_at can't be later than noon")
        if isinstance(self.llm_provider, str):
            self.llm_provider = LLMProvider(self.llm_provider)
        raw_presets = cast("list[Any]", self.alarm_presets)
        if raw_presets:
            normalized: list[AlarmPreset] = []
            for preset in raw_presets:
                if isinstance(preset, AlarmPreset):
                    normalized.append(preset)
                elif hasattr(preset, "model_dump"):
                    normalized.append(AlarmPreset.from_dict(preset.model_dump()))
                elif isinstance(preset, dict):
                    normalized.append(AlarmPreset.from_dict(preset))
            self.alarm_presets = normalized
        raw_calendar_settings: Any = self.calendar_entry_notification_settings
        if not isinstance(raw_calendar_settings, CalendarEntryNotificationSettings):
            if hasattr(raw_calendar_settings, "model_dump"):
                self.calendar_entry_notification_settings = (
                    CalendarEntryNotificationSettings.from_dict(
                        raw_calendar_settings.model_dump()
                    )
                )
            elif isinstance(raw_calendar_settings, dict):
                self.calendar_entry_notification_settings = (
                    CalendarEntryNotificationSettings.from_dict(raw_calendar_settings)
                )
            elif raw_calendar_settings is None:
                self.calendar_entry_notification_settings = (
                    CalendarEntryNotificationSettings()
                )
        raw_signals = cast("list[Any]", self.status_signals)
        if raw_signals:
            normalized_signals: list[StatusSignal] = []
            seen: set[str] = set()
            for signal in raw_signals:
                candidate: StatusSignal | None = None
                if isinstance(signal, StatusSignal):
                    candidate = signal
                elif hasattr(signal, "model_dump"):
                    candidate = StatusSignal.from_dict(signal.model_dump())
                elif isinstance(signal, Mapping):
                    candidate = StatusSignal.from_dict(signal)
                if candidate is None:
                    continue
                key = candidate.slug.casefold()
                if key in seen:
                    continue
                seen.add(key)
                normalized_signals.append(candidate)
            self.status_signals = normalized_signals or _default_status_signals()


@dataclass(kw_only=True)
class Credentials(BaseValueObject):
    """What the password is checked against. Kept apart from UserSettings on purpose."""

    hashed_password: str = field(repr=False)


# Settings where null means "not set". For the others, it means "leave it alone".
_CLEARABLE = {"name", "llm_provider", "timezone", "morning_overview_time"}


@dataclass(kw_only=True)
class UserSettingsUpdate(BaseRequestObject):
    """Partial settings update (PATCH-like).

    Carries only the fields the client provided (including explicit nulls), and knows how
    to merge into existing settings without wiping unspecified fields.
    """

    data: dict[str, Any] = field(default_factory=dict)

    @classmethod
    def from_dict(cls, data: Mapping[str, Any]) -> "UserSettingsUpdate":
        allowed_keys = {field_info.name for field_info in fields(UserSettings)}
        return cls(data={k: v for k, v in data.items() if k in allowed_keys})

    def merge(self, current: UserSettings) -> UserSettings:
        """Return the settings with this update applied."""
        changes = {
            key: value
            for key, value in self.data.items()
            if value is not None or key in _CLEARABLE
        }
        key = "calendar_entry_notification_settings"
        if key in self.data and self.data[key] is None:
            changes[key] = CalendarEntryNotificationSettings(enabled=False, rules=[])
        existing = {
            field_info.name: getattr(current, field_info.name)
            for field_info in fields(current)
        }
        return UserSettings.from_dict({**existing, **changes})

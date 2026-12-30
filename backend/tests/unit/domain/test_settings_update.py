"""Unit tests for merging settings updates."""

from datetime import time

import pytest

from lykke.domain.value_objects import UserSettings, UserSettingsUpdate

CURRENT = UserSettings(
    name="Sam",
    timezone="America/Chicago",
    template_defaults=["workday"] * 7,
    morning_overview_time=time(7, 30),
)


def test_only_changes_what_was_sent() -> None:
    merged = UserSettingsUpdate.from_dict({"timezone": "UTC", "unknown": 1}).merge(
        CURRENT
    )

    assert merged.timezone == "UTC"
    assert merged.name == "Sam"
    assert merged.template_defaults == ["workday"] * 7
    assert merged.morning_overview_time == time(7, 30)
    assert CURRENT.timezone == "America/Chicago"


@pytest.mark.parametrize("key", ["name", "timezone", "morning_overview_time"])
def test_null_clears_what_can_be_empty(key: str) -> None:
    merged = UserSettingsUpdate.from_dict({key: None}).merge(CURRENT)

    assert getattr(merged, key) is None


def test_null_leaves_the_rest_alone() -> None:
    merged = UserSettingsUpdate.from_dict({"template_defaults": None}).merge(CURRENT)

    assert merged.template_defaults == ["workday"] * 7


@pytest.mark.parametrize("value", [None, {"enabled": False, "rules": []}])
def test_reminders_can_be_turned_off(value: dict | None) -> None:
    assert CURRENT.calendar_entry_notification_settings.rules

    merged = UserSettingsUpdate.from_dict(
        {"calendar_entry_notification_settings": value}
    ).merge(CURRENT)

    assert merged.calendar_entry_notification_settings.enabled is False
    assert merged.calendar_entry_notification_settings.rules == []

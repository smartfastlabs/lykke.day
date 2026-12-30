"""How notifications are worded."""

import pytest

from lykke.application.notifications import format_calendar_entry_when


@pytest.mark.parametrize(
    ("minutes_before", "expected"),
    [
        (0, "now"),
        (1, "in 1 minute"),
        (45, "in 45 minutes"),
        (90, "in 1 hour 30 minutes"),
        (1440, "in 1 day"),
        (2 * 1440 + 60, "in 2 days 1 hour"),
    ],
)
def test_how_long_until_a_meeting(minutes_before: int, expected: str) -> None:
    assert format_calendar_entry_when(minutes_before) == expected

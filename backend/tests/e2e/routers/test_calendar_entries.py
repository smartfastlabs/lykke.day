"""E2E tests for calendar entry routes."""

from datetime import time

import pytest

from lykke.core.utils.dates import DayClock
from lykke.domain.value_objects import CalendarEntryAttendanceStatus
from lykke.infrastructure.repositories import CalendarEntryRepository


@pytest.mark.asyncio
async def test_a_meeting_moves_to_the_day_it_is_on_now(authenticated_client) -> None:
    client = await authenticated_client()
    clock = DayClock()
    created = client.post(
        "/calendar-entries/",
        json={
            "name": "Dentist",
            "starts_at": clock.at(clock.today(), time(10)).isoformat(),
            "ends_at": clock.at(clock.today(), time(11)).isoformat(),
        },
    ).json()

    # At 1am it's still part of tomorrow, although the date is the day after.
    changed = client.put(
        f"/calendar-entries/{created['id']}",
        json={
            "starts_at": clock.at(clock.tomorrow(), time(1)).isoformat(),
            "ends_at": clock.at(clock.tomorrow(), time(2)).isoformat(),
            "attendance_status": "NOT_GOING",
        },
    )

    assert changed.status_code == 200
    assert changed.json()["name"] == "Dentist"
    assert changed.json()["date"] == clock.tomorrow().isoformat()
    [entry] = await CalendarEntryRepository().all()
    assert entry.starts_at == clock.at(clock.tomorrow(), time(1))
    assert entry.attendance_status == CalendarEntryAttendanceStatus.NOT_GOING

"""Unit tests for what updates change and empty."""

import pytest

from lykke.domain.value_objects import (
    CalendarEntryAttendanceStatus,
    CalendarEntryUpdateObject,
)
from lykke.presentation.api.routers.utils import get_cleared_fields
from lykke.presentation.api.schemas import CalendarEntryUpdateSchema


def test_none_keeps_a_field_and_cleared_empties_it() -> None:
    update = CalendarEntryUpdateObject(name="Standup", cleared=["attendance_status"])

    assert update.changes() == {"name": "Standup", "attendance_status": None}


def test_what_an_entity_needs_cannot_be_emptied() -> None:
    with pytest.raises(ValueError, match="These can't be empty: starts_at"):
        CalendarEntryUpdateObject(cleared=["starts_at"])


@pytest.mark.parametrize(
    ("request_data", "expected"),
    [
        ({}, []),
        ({"attendance_status": None}, ["attendance_status"]),
        ({"attendance_status": CalendarEntryAttendanceStatus.MISSED}, []),
        # Meetings always have a name, so null means the same as leaving it out.
        ({"name": None}, []),
    ],
)
def test_a_request_empties_what_it_sends_as_null(
    request_data: dict[str, object], expected: list[str]
) -> None:
    data = CalendarEntryUpdateSchema.model_validate(request_data)

    assert get_cleared_fields(data, CalendarEntryUpdateObject) == expected

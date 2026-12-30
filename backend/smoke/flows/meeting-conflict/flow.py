from lykke.domain.value_objects import CalendarEntryAttendanceStatus
from smoke.world import World


async def seed(world: World) -> None:
    (await world.calendar("Work")).meeting("Budget review", "10:00")
    (await world.calendar("Personal")).meeting("Dentist", "10:00")


async def check(world: World) -> None:
    dentist = await world.find_meeting("Dentist")
    review = await world.find_meeting("Budget review")
    assert dentist.calendar_id != review.calendar_id
    assert dentist.attendance_status == CalendarEntryAttendanceStatus.NOT_GOING
    assert review.attendance_status is None, review.attendance_status

    assert await world.reminder_times("Budget review") == ["09:50", "09:55"]
    assert await world.reminder_times("Dentist") == ["09:50"]
    pushes = await world.pushes()
    assert len(pushes) == 3, f"{len(pushes)} notifications instead of 3"

from lykke.domain.value_objects import CalendarEntryAttendanceStatus, TaskStatus
from smoke.world import World

# The app says so itself, when something is done while Lykke is stopped.
REFUSED = ("Page error: Can't reach Lykke. Try again in a moment.",)


async def seed(world: World) -> None:
    await world.meeting("Standup", "10:00", minutes=15)
    await world.meeting("Dentist", "10:05")
    await world.task("Water the plants")
    await world.task("Pay rent")


async def check(world: World) -> None:
    standup = await world.find_meeting("Standup")
    assert standup.attendance_status == CalendarEntryAttendanceStatus.NOT_GOING
    assert await world.reminder_times("Standup") == ["09:50"]
    assert await world.reminder_times("Dentist") == ["09:55", "10:00"]
    assert (await world.find_task("Water the plants")).status == TaskStatus.COMPLETE
    assert (await world.find_task("Pay rent")).status == TaskStatus.NOT_STARTED

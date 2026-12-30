from lykke.domain.value_objects import CalendarEntryAttendanceStatus as Status
from smoke.world import World


async def seed(world: World) -> None:
    await world.meeting("Standup", "10:00", minutes=15)
    await world.meeting("Dentist", "11:00")
    await world.meeting("Call with Kim", "13:00")


async def check(world: World) -> None:
    expected = {
        "Standup": (Status.MISSED, ["09:50", "09:55"]),
        "Dentist": (None, ["10:50", "10:55"]),
        "Call with Kim": (Status.NOT_GOING, []),
    }
    for name, (status, reminders) in expected.items():
        meeting = await world.find_meeting(name)
        assert meeting.attendance_status == status, (name, meeting.attendance_status)
        sent = await world.reminder_times(name)
        assert sent == reminders, (name, sent)

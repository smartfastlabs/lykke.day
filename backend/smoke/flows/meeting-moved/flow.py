from smoke.world import World


async def seed(world: World) -> None:
    (await world.calendar("Work")).meeting("Budget review", "14:00")


async def move_meeting(world: World) -> None:
    (await world.calendar("Work")).move("Budget review", to="15:00")


async def check(world: World) -> None:
    meeting = await world.find_meeting("Budget review")
    assert meeting.starts_at == world.at("15:00"), meeting.starts_at
    assert await world.reminder_times("Budget review") == ["14:50", "14:55"]
    pushes = await world.pushes()
    assert len(pushes) == 3, f"{len(pushes)} notifications instead of 3"

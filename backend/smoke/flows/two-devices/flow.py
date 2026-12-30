from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.routine(
        "Morning", [SeedTask("Make bed"), SeedTask("Stretch"), SeedTask("Read")]
    )
    await world.meeting("Dentist", "15:00")
    await world.meeting("Review", "16:00", day=1)


async def move_dentist(world: World) -> None:
    await world.move_meeting("Dentist", "15:00", day=1)


async def move_review(world: World) -> None:
    await world.move_meeting("Review", "16:00")


async def check(world: World) -> None:
    await world.find_task("Call grandma", day=1)
    assert await world.meetings() == ["Lunch with Kim", "Review"]
    assert await world.meetings(day=1) == ["Dentist"]

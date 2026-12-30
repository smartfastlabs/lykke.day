from smoke.world import World


async def seed(world: World) -> None:
    await world.alarm("Take pills", "20:00")
    await world.meeting("Dentist", "11:00")
    await world.meeting("Dinner", "21:30")
    await world.task("Unpack", after="18:00")
    # The devices are in Chicago again, but Lykke doesn't know that yet.
    world.user_settings(timezone="Europe/Copenhagen")


async def check(world: World) -> None:
    assert world.user_settings().timezone == "America/Chicago"
    assert await world.meetings() == ["Dentist", "Dinner"]
    for name in ("Dentist", "Dinner"):
        assert len(await world.reminder_times(name)) == 2, name

from smoke.world import World


# An alarm in the past.
REFUSED = ("POST /api/me/today/alarms answered 400",)


async def seed(world: World) -> None:
    await world.alarm("Wake up", "06:30")
    await world.cancel_alarm("Wake up")
    # Without anything to do, the home page says that the day is over.
    await world.task("Water plants")


async def check(world: World) -> None:
    today = await world.find_day()
    names = sorted(alarm.name for alarm in today.alarms)
    assert names == ["Tea is ready", "Wake up"], names

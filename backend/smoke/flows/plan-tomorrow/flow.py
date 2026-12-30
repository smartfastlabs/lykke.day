from lykke.domain.value_objects import DayOfWeek
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.alarm("Wake up", "06:30")
    await world.routine("Morning", [SeedTask("Make bed")])
    # Not on a Wednesday.
    await world.routine(
        "Packing", [SeedTask("Suitcase")], weekdays=[DayOfWeek.SATURDAY]
    )


async def check(world: World) -> None:
    tomorrow = await world.find_day(day=1)
    assert tomorrow.starts_at == world.at("05:00", day=1), tomorrow.starts_at
    # The end of that day, and not its beginning.
    assert tomorrow.ends_at == world.at("01:00", day=1), tomorrow.ends_at
    assert [alarm.name for alarm in tomorrow.alarms] == ["Early train"]
    for name in ("Make bed", "Suitcase", "Pack lunch", "Tickets are in the drawer"):
        await world.find_task(name, day=1)

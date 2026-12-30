from lykke.domain.value_objects import TaskStatus
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.routine(
        "Morning", [SeedTask("Make bed"), SeedTask("Stretch"), SeedTask("Read")]
    )
    await world.routine(
        "Evening",
        [SeedTask("Dishes", after="20:00"), SeedTask("Lock up", after="20:00")],
    )


async def check(world: World) -> None:
    expected = {
        "Make bed": TaskStatus.COMPLETE,
        "Stretch": TaskStatus.PUNT,
        "Read": TaskStatus.PUNT,
        "Dishes": TaskStatus.COMPLETE,
        "Lock up": TaskStatus.COMPLETE,
    }
    statuses = {name: (await world.find_task(name)).status for name in expected}
    assert statuses == expected, statuses

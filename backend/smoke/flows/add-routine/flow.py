from lykke.domain.value_objects import DayOfWeek
from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.routine("Morning", [SeedTask("Stretch")])
    await world.routine(
        "Cleaning",
        [SeedTask("Vacuum"), SeedTask("Mop the floor", after="14:00")],
        weekdays=[DayOfWeek.SATURDAY],
    )
    await world.routine("Laundry", [SeedTask("Wash")], weekdays=[DayOfWeek.WEDNESDAY])


async def check(world: World) -> None:
    expected = {
        0: {"Stretch": "NOT_STARTED", "Vacuum": "COMPLETE", "Mop the floor": "PUNT"},
        1: {"Stretch": "NOT_STARTED", "Wash": "NOT_STARTED"},
        4: {
            "Stretch": "NOT_STARTED",
            "Vacuum": "NOT_STARTED",
            "Mop the floor": "NOT_STARTED",
        },
    }
    for day, statuses in expected.items():
        tasks = await world.tasks(day=day)
        assert len(tasks) == len(statuses), (day, tasks)
        assert {task.name: task.status.value for task in tasks} == statuses, day

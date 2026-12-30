from smoke.world import SeedTask, World


async def seed(world: World) -> None:
    await world.routine("Evening", [SeedTask("Dishes")])
    await world.all_day_event("Mom's birthday", day=1)
    await world.meeting("Standup", "10:00", day=1)


async def check(world: World) -> None:
    assert await world.reminder_times("Mom's birthday") == []
    assert await world.reminder_times("Standup") == ["09:50", "09:55"]
    alarms = [alarm.name for alarm in (await world.find_day(day=1)).alarms]
    assert alarms == ["Calendar reminder: Standup"], alarms

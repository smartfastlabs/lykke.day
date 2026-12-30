from lykke.domain.value_objects import AlarmStatus
from smoke.world import World


async def seed(world: World) -> None:
    await world.alarm("Morning music", "08:00", url="https://youtu.be/dQw4w9WgXcQ")
    await world.alarm("Take pills", "08:00")
    await world.alarm("Read the news", "09:00", url="https://news.example.com/")
    await world.alarm("Leave for work", "09:30")
    await world.task("Water the plants")


async def check(world: World) -> None:
    for alarm in (await world.find_day()).alarms:
        assert alarm.status == AlarmStatus.CANCELLED, alarm

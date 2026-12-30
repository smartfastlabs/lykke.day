from lykke.domain.value_objects import EventCategory
from smoke.world import World


async def seed(world: World) -> None:
    await world.meeting("Standup", "10:00")


async def check(world: World) -> None:
    concert = await world.find_meeting("Concert")
    assert concert.category == EventCategory.SOCIAL, concert.category
    assert concert.starts_at == world.at("10:30", day=2), concert.starts_at
    assert concert.ends_at == world.at("11:00", day=2), concert.ends_at
    sent = {
        name: await world.reminder_times(name)
        for name in ("Standup", "Concert", "Dentist")
    }
    assert sent == {"Standup": [], "Concert": ["10:30"], "Dentist": []}, sent

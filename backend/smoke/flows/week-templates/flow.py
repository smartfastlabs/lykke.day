from lykke.domain.entities import DayTemplateEntity
from smoke.world import SeedTask, World

# A template that's in use.
REFUSED = (
    f"DELETE /api/day-templates/{DayTemplateEntity.id_from_slug('lazy day')} answered 400",
)


async def seed(world: World) -> None:
    await world.routine("Evening", [SeedTask("Dishes")])


async def check(world: World) -> None:
    saturday = await world.find_day(day=1)
    assert saturday.template is not None
    assert saturday.template.slug == "slow day", saturday.template.slug
    assert saturday.starts_at == world.at("09:00", day=1), saturday.starts_at
    sunday = await world.find_day(day=2)
    assert sunday.alarms == [], sunday.alarms

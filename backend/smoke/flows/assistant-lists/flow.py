from lykke.domain.value_objects.time_block import TimeBlockCategory, TimeBlockType
from lykke.infrastructure.repositories import (
    FactoidRepository,
    TacticRepository,
    TimeBlockDefinitionRepository,
    TriggerRepository,
)
from smoke.world import World


async def seed(world: World) -> None:
    await world.task("Water the plants")


async def check(world: World) -> None:
    [factoid] = await FactoidRepository().all()
    assert factoid.content == "Allergic to peanuts"

    [block] = await TimeBlockDefinitionRepository().all()
    assert block.name == "Deep work"
    assert block.description == "", block.description
    assert (block.type, block.category) == (
        TimeBlockType.FOCUS,
        TimeBlockCategory.PLANNING,
    )

    assert [tactic.name for tactic in await TacticRepository().all()] == ["Walk"]
    assert await TriggerRepository().all() == []

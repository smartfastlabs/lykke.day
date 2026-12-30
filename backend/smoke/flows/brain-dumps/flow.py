import sqlite3
from contextlib import closing

from lykke.core.config import settings
from smoke.world import World


async def seed(world: World) -> None:
    await world.task("Water the plants")


async def check(world: World) -> None:
    assert await world.brain_dumps() == {
        "Gift for Kim": "PUNT",
        "Learn to juggle": "ACTIVE",
        "Late thought": "ACTIVE",
    }
    with closing(sqlite3.connect(settings.data_dir / "lykke.db")) as database:
        saved = [text for (text,) in database.execute("SELECT text FROM brain_dumps")]
    assert all(text.startswith("enc:") for text in saved), saved

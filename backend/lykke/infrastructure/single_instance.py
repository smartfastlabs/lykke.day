"""Making sure that Lykke runs only once."""

import fcntl
from collections.abc import Iterator
from contextlib import contextmanager

from lykke.infrastructure.database.utils import prepare_database_file


@contextmanager
def only_instance() -> Iterator[None]:
    """Refuse to start if another process already runs Lykke with this database.

    Two of them would each send every notification, and wouldn't tell their open apps what
    the other one changed. The lock goes away with the process, however that ends.
    """
    with prepare_database_file().with_suffix(".lock").open("w") as lock:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            raise RuntimeError("Lykke is already running on this machine") from None
        yield

"""Transaction management using context variables."""

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from contextvars import ContextVar, Token

from sqlalchemy.ext.asyncio import AsyncConnection

from .utils import get_engine, get_write_engine

# Context variable to store the active transaction connection
_transaction_connection: ContextVar[AsyncConnection | None] = ContextVar(
    "transaction_connection",
    default=None,
)


def get_transaction_connection() -> AsyncConnection | None:
    """Get the active transaction connection if one exists.

    Returns:
        The active transaction connection, or None if no transaction is active.
    """
    return _transaction_connection.get()


def set_transaction_connection(conn: AsyncConnection) -> Token[AsyncConnection | None]:
    """Set the active transaction connection.

    Args:
        conn: The connection to set as the active transaction.

    Returns:
        A token that can be used to reset the connection later.
    """
    return _transaction_connection.set(conn)


def reset_transaction_connection(token: Token[AsyncConnection | None]) -> None:
    """Reset the transaction connection to its previous state.

    Args:
        token: The token returned from set_transaction_connection.
    """
    _transaction_connection.reset(token)


@asynccontextmanager
async def open_connection(*, for_write: bool = False) -> AsyncIterator[AsyncConnection]:
    """Join the active transaction, or open a connection if there isn't one."""
    active = get_transaction_connection()
    if active is not None:
        yield active
    elif for_write:
        async with get_write_engine().begin() as conn:
            yield conn
    else:
        async with get_engine().connect() as conn:
            yield conn

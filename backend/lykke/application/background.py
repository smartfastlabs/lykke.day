"""Handing work to the background, once what it needs has been saved."""

from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
from typing import TYPE_CHECKING, Protocol

if TYPE_CHECKING:
    from collections.abc import Iterator

    from lykke.application.commands.base import Command

_after_commit: ContextVar[list[Command] | None] = ContextVar(
    "after_commit", default=None
)


class BackgroundProtocol(Protocol):
    """Runs commands without anybody waiting for them."""

    def start(self, command: Command) -> None:
        """Start a command. Commands of the same type run one after another."""


def run_after_commit(command: Command) -> None:
    """Run a command in the background once the current unit of work is saved.

    Use this for anything slow, such as asking a model or sending a notification: until a
    unit of work is done, nothing else can save.
    """
    commands = _after_commit.get()
    if commands is None:
        raise RuntimeError("There is no unit of work to wait for")
    commands.append(command)


@contextmanager
def collect_commands() -> Iterator[list[Command]]:
    """Collect what is asked to run after the commit."""
    commands: list[Command] = []
    token = _after_commit.set(commands)
    try:
        yield commands
    finally:
        _after_commit.reset(token)

"""A stand-in for running commands in the background."""

from lykke.application.background import BackgroundProtocol
from lykke.application.commands.base import Command


class RecordingBackground(BackgroundProtocol):
    """Remembers commands instead of running them."""

    def __init__(self) -> None:
        self.commands: list[Command] = []

    def start(self, command: Command) -> None:
        self.commands.append(command)

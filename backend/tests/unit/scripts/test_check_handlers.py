"""Tests for the script that checks handlers against the project's patterns."""

from pathlib import Path

import pytest

from scripts.check_handlers import BACKEND, check_file, main

COMMAND = '''
from dataclasses import dataclass
from uuid import UUID

from lykke.application.commands.base import BaseCommandHandler, Command
from lykke.application.repositories import TaskRepositoryReadOnlyProtocol
from lykke.domain.entities import *


@dataclass(frozen=True)
class FinishTaskCommand(Command):
    """Command to finish a task."""

    task_id: UUID


class FinishTaskHandler(BaseCommandHandler[FinishTaskCommand, TaskEntity]):
    """Finishes a task."""

    task_ro_repo: TaskRepositoryReadOnlyProtocol

    async def handle(self, command: FinishTaskCommand) -> TaskEntity:
        """Finish the task."""
        async with self.new_uow() as uow:
            return uow.add(await self.task_ro_repo.get(command.task_id))
'''
QUERY = (
    COMMAND.replace("Command", "Query")
    .replace("command", "query")
    .replace("lykke.application.querys.base", "lykke.application.queries.base")
    .replace(
        """        async with self.new_uow() as uow:
            return uow.add(await self.task_ro_repo.get(query.task_id))
""",
        "        return await self.task_ro_repo.get(query.task_id)\n",
    )
)
SOURCES = {"commands": COMMAND, "queries": QUERY}


@pytest.fixture
def check(tmp_path: Path):
    """Return a function that checks source code as if it were a handler file."""
    application = tmp_path / "backend" / "lykke" / "application"
    for folder, name in (("commands", "Command"), ("queries", "Query")):
        package = application / folder / "task"
        package.mkdir(parents=True)
        (package / "__init__.py").write_text(
            f"from .finish_task import FinishTask{name}, FinishTaskHandler\n"
        )
        (application / folder / "base.py").write_text(
            f"class {name}: ...\nclass {name}Handler: ...\n"
            f"class Base{name}Handler({name}Handler): ...\n"
        )

    def run(source: str, folder: str = "commands", package: str = "task") -> str:
        file = application / folder / package / "finish_task.py"
        file.parent.mkdir(exist_ok=True)
        file.write_text(source)
        return "\n".join(problem for _, problem in check_file(file))

    return run


@pytest.mark.parametrize("folder", ["commands", "queries"])
def test_accepts_a_handler_that_follows_the_patterns(check, folder):
    assert check(SOURCES[folder], folder) == ""


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("@dataclass(frozen=True)", "@dataclass", "must be @dataclass(frozen=True)"),
        ("@dataclass(frozen=True)\n", "", "must be @dataclass(frozen=True)"),
        ("FinishTaskCommand(Command)", "FinishTaskCommand", "must extend Command"),
        ("(BaseCommandHandler[FinishTaskCommand, TaskEntity])", "", "must extend Base"),
        ("BaseCommandHandler[", "CommandHandler[", "must extend BaseCommandHandler"),
        ("FinishTaskHandler", "EndTaskHandler", "Name them as a pair"),
        ("FinishTaskHandler", "FinishTask", "must be named ...Handler"),
        ("FinishTaskHandler", "EndTaskHandler", "Export EndTaskHandler from task/"),
        ("async def handle", "def handle", "must be async"),
        ("async def handle", "async def run", "needs `async def handle"),
        ("self, command:", "self, cmd:", "must take only self and `command`"),
        (") -> TaskEntity", ") -> None", "handle() returns None, but the class says"),
        (") -> TaskEntity", ")", "needs a return type"),
        ("TaskEntity", "tuple[TaskEntity, int]", "Return an entity"),
        ("TaskEntity", "dict[str, str] | None", "Return an entity"),
        ("TaskEntity", "list[dict[str, str]]", "Return an entity"),
        (
            "    task_ro_repo: TaskRepositoryReadOnlyProtocol\n",
            "",
            "self.task_ro_repo isn't declared",
        ),
        (
            "task_ro_repo: TaskRepositoryReadOnlyProtocol",
            "task_ro_repo: TaskRepository",
            "must be typed as a ...RepositoryReadOnlyProtocol",
        ),
        ("self.new_uow()", "self._uow_factory.create(self.user)", "Use self.new_uow()"),
        (
            "from uuid import UUID",
            "from lykke.infrastructure.repositories import TaskRepository",
            "Imports lykke.infrastructure.repositories",
        ),
        ("from uuid import UUID", "from lykke import presentation", "Imports lykke.pr"),
        ("from uuid import UUID", "from uuid import (", "can't read this"),
        (
            '    """Finishes a task."""\n',
            "    def __init__(self, *, user, **rest):\n"
            "        super().__init__(user=user, **rest)\n",
            "Remove __init__",
        ),
    ],
)
def test_reports_what_breaks_a_pattern(check, old, new, problem):
    assert old in COMMAND
    assert problem in check(COMMAND.replace(old, new))


def test_queries_cannot_use_a_unit_of_work(check):
    source = QUERY.replace(
        "        return await", "        self.new_uow()\n        return await"
    )
    assert "Queries only read" in check(source, "queries")


@pytest.mark.parametrize(
    ("old", "new"),
    [
        ("TaskEntity", "list[TaskEntity]"),
        (
            "from uuid import UUID",
            "from typing import TYPE_CHECKING\n"
            "if TYPE_CHECKING:\n    from lykke.infrastructure.database import Table",
        ),
        (
            '    """Finishes a task."""\n',
            "    def __init__(self, *, user, clock, **rest):\n"
            "        super().__init__(user=user, **rest)\n"
            "        self.clock = clock\n",
        ),
    ],
)
def test_allows_exceptions_to_the_patterns(check, old, new):
    source = COMMAND.replace(old, new)
    assert check(source) == ""


def test_finds_repositories_declared_by_a_mixin(check, tmp_path):
    (tmp_path / "backend/lykke/application/mixin.py").write_text(
        "class Mixin:\n    task_ro_repo: TaskRepositoryReadOnlyProtocol\n"
    )
    source = (
        COMMAND.replace("    task_ro_repo: TaskRepositoryReadOnlyProtocol\n", "")
        .replace("(BaseCommandHandler[", "(Mixin, BaseCommandHandler[")
        .replace("from uuid import UUID", "from lykke.application.mixin import Mixin")
    )
    assert check(source) == ""


def test_sign_in_handlers_may_work_without_a_user(check, tmp_path):
    source = COMMAND.replace("BaseCommandHandler", "CommandHandler").replace(
        "self.new_uow()", "self._uow_factory.create(owner)"
    )
    assert check(source, package="auth").startswith("Export FinishTaskHandler")
    assert "must extend" not in check(source, package="auth")


def test_ignores_other_files():
    assert check_file(BACKEND / "lykke/application/commands/base.py") == []
    assert check_file(BACKEND / "lykke/application/base_handler.py") == []


def test_says_where_the_problem_is_and_what_the_rules_are(tmp_path, capsys):
    file = tmp_path / "backend/lykke/application/commands/task/finish_task.py"
    file.parent.mkdir(parents=True)
    file.write_text(COMMAND.replace("async def handle", "def handle"))

    assert main([str(file)]) == 1

    output = capsys.readouterr().out
    assert "backend/lykke/application/commands/task/finish_task.py:" in output
    assert "backend/lykke/application/commands/AGENTS.md" in output

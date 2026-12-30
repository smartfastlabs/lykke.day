"""Tests for the script that checks repositories against the project's patterns."""

from pathlib import Path

import pytest

from scripts.check_repositories import (
    BACKEND,
    PROTOCOLS,
    REPOSITORIES,
    check_file,
    main,
)

REPOSITORY = """
from sqlalchemy import select

from lykke.domain import value_objects
from lykke.domain.entities import NoteEntity


class NoteRepository(UserScopedBaseRepository[NoteEntity, value_objects.NoteQuery]):
    Object = NoteEntity
    table = notes_tbl
    QueryClass = value_objects.NoteQuery

    def build_query(self, query: value_objects.NoteQuery) -> Select[tuple]:
        stmt = super().build_query(query)
        if query.date is not None:
            stmt = stmt.where(self.table.c.date == query.date)
        if query.title is not None:
            stmt = stmt.where(self.table.c.title == query.title)
        return stmt

    @staticmethod
    def entity_to_row(note: NoteEntity) -> dict[str, Any]:
        row: dict[str, Any] = {"id": note.id, "user_id": note.user_id}
        row["title"] = note.title
        if note.tags:
            row["tags"] = [tag.value for tag in note.tags]
        else:
            row["tags"] = []
        return row

    @classmethod
    def row_to_entity(cls, row: dict[str, Any]) -> NoteEntity:
        return NoteEntity(**row)

    async def list_titles(self) -> list[str]:
        async with self._get_connection() as conn:
            stmt = self._apply_user_scope(select(self.table))
            return [row["title"] for row in await conn.execute(stmt)]
"""

PROTOCOL = '''
class NoteRepositoryReadOnlyProtocol(ReadOnlyRepositoryProtocol[NoteEntity]):
    """Read-only protocol."""

    Query = value_objects.NoteQuery

    async def list_titles(self) -> list[str]:
        """Return all titles."""
        ...


class NoteRepositoryReadWriteProtocol(ReadWriteRepositoryProtocol[NoteEntity]):
    """Read-write protocol."""

    Query = value_objects.NoteQuery
'''

OTHER_FILES = {
    PROTOCOLS / "note_repository.py": PROTOCOL,
    PROTOCOLS / "__init__.py": """
__all__ = ["NoteRepositoryReadOnlyProtocol", "NoteRepositoryReadWriteProtocol"]
""",
    REPOSITORIES / "note.py": REPOSITORY,
    REPOSITORIES / "__init__.py": '__all__ = ["NoteRepository"]',
    REPOSITORIES / "base/repository.py": """
class UserScopedBaseRepository:
    async def get(self, key): ...
""",
    "lykke/domain/value_objects/query.py": """
class BaseQuery:
    limit: int | None = None

class DateQuery(BaseQuery):
    date: date | None = None

class NoteQuery(DateQuery):
    title: str | None = None
""",
    "lykke/infrastructure/database/tables/notes.py": """
class Note(HasUser, Base):
    __tablename__ = "notes"
    id = Column(UUID, primary_key=True)
    title: Mapped[str] = mapped_column(String)
    tags = Column(JSONB)

notes_tbl = Note.__table__
""",
    "lykke/infrastructure/database/tables/mixins.py": """
class HasUser:
    user_id = Column(UUID)
""",
    "lykke/application/unit_of_work.py": """
class ReadOnlyRepositories(Protocol):
    note_ro_repo: NoteRepositoryReadOnlyProtocol
""",
    "lykke/infrastructure/repository_factories.py": "NoteRepository(user=self.user)",
    "lykke/infrastructure/unit_of_work.py": """
REPOSITORIES = {NoteEntity: "_note_rw_repo"}
NoteRepository(user=self.user)
""",
}


@pytest.fixture
def backend(tmp_path: Path) -> Path:
    folder = tmp_path / "backend"
    for name, source in OTHER_FILES.items():
        (folder / name).parent.mkdir(parents=True, exist_ok=True)
        (folder / name).write_text(source)
    return folder


def problems(file: Path) -> str:
    return "\n".join(problem for _, problem in check_file(file))


def change(file: Path, old: str, new: str) -> None:
    source = file.read_text()
    assert old in source
    file.write_text(source.replace(old, new))


def test_accepts_a_repository_that_follows_the_patterns(backend):
    assert problems(backend / REPOSITORIES / "note.py") == ""
    assert problems(backend / PROTOCOLS / "note_repository.py") == ""


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("UserScopedBaseRepository[", "OtherRepository[", "must extend UserScoped"),
        ("    Object = NoteEntity\n", "", "Set Object = NoteEntity"),
        ("    table = notes_tbl\n", "", "Set table on NoteRepository"),
        ("QueryClass = value_objects.NoteQuery", "QueryClass = BaseQuery", "Set Query"),
        ("def entity_to_row", "def to_row", "needs entity_to_row()"),
        ("    @staticmethod\n", "", "must be a @staticmethod"),
        ("    @classmethod\n    def row", "    def row", "must be a @classmethod"),
        ('        else:\n            row["tags"] = []\n', "", "only sets tags in some"),
        ('        row["title"] = note.title\n', "", "doesn't set the column title"),
        ("super().build_query(query)", "select(self.table)", "must start from super()"),
        ("query.title", "query.name", "ignores NoteQuery.title"),
        ("query.date", "query.day", "ignores NoteQuery.date"),
        (
            "self.table.c.date == query.date",
            "c.user_id == self.user_id",
            "leave user_id",
        ),
        (
            "self._apply_user_scope(select(self.table))",
            "select(self.table)",
            "limit it",
        ),
        (
            "def list_titles",
            "def titles",
            "doesn't have NoteRepositoryReadOnlyProtocol.",
        ),
        ("from sqlalchemy import", "from lykke.presentation import", "can't import"),
        (
            "from sqlalchemy import select",
            "from sqlalchemy import (",
            "can't read this",
        ),
    ],
)
def test_reports_what_breaks_a_pattern(backend, old, new, problem):
    file = backend / REPOSITORIES / "note.py"
    change(file, old, new)
    assert problem in problems(file)


@pytest.mark.parametrize(
    ("name", "old", "problem"),
    [
        (REPOSITORIES / "__init__.py", '"NoteRepository"', "Export NoteRepository"),
        (
            "lykke/application/unit_of_work.py",
            "note_ro_repo: NoteRepositoryReadOnlyProtocol",
            "to ReadOnlyRepositories",
        ),
        (
            "lykke/infrastructure/repository_factories.py",
            "NoteRepository(user=self.user)",
            "in SqlAlchemyReadOnlyRepositories",
        ),
        (
            "lykke/infrastructure/unit_of_work.py",
            "NoteRepository(user=self.user)",
            "in SqlAlchemyUnitOfWork",
        ),
        (
            "lykke/infrastructure/unit_of_work.py",
            'NoteEntity: "_note_rw_repo"',
            "Add NoteEntity to the entities",
        ),
    ],
)
def test_reports_a_repository_that_is_not_registered(backend, name, old, problem):
    change(backend / name, old, "")
    assert problem in problems(backend / REPOSITORIES / "note.py")


def test_reports_missing_protocols_and_another_query(backend):
    repository = backend / REPOSITORIES / "note.py"
    protocol = backend / PROTOCOLS / "note_repository.py"
    change(protocol, "value_objects.NoteQuery", "value_objects.OtherQuery")
    assert "but its protocols use OtherQuery" in problems(repository)

    protocol.unlink()
    assert "NoteRepository needs protocols in" in problems(repository)


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        (
            "NoteRepositoryReadWriteProtocol",
            "Other",
            "ends in RepositoryReadWriteProtocol",
        ),
        (
            "(ReadOnlyRepositoryProtocol[NoteEntity])",
            "(Protocol)",
            "must extend ReadOnly",
        ),
        (
            "(ReadWriteRepositoryProtocol[Note",
            "(ReadWriteRepositoryProtocol[Tag",
            "differ",
        ),
        ("async def list_titles", "def list_titles", "list_titles() must be async"),
        ("        ...\n", "        return []\n", "list_titles() has code"),
        ("def list_titles", "def set_titles", "belongs in the ReadWrite protocol"),
        ("def list_titles", "def list_tags", "NoteRepository doesn't have list_tags()"),
        (
            "class NoteRepositoryReadOnly",
            "class NewRepositoryReadOnly",
            "Export NewRepo",
        ),
        ("\nclass", "\nimport lykke.infrastructure\nclass", "can't import lykke.infra"),
    ],
)
def test_reports_what_breaks_a_protocol_pattern(backend, old, new, problem):
    file = backend / PROTOCOLS / "note_repository.py"
    change(file, old, new)
    assert problem in problems(file)


def test_a_row_may_be_returned_early_or_not_at_all(backend):
    file = backend / REPOSITORIES / "note.py"
    change(
        file,
        '        row["title"] = note.title\n',
        "        if not note.title:\n"
        '            raise ValueError("A note needs a title")\n'
        "        else:\n"
        '            row["title"] = note.title\n',
    )
    assert problems(file) == ""


def test_ignores_other_files():
    assert check_file(BACKEND / REPOSITORIES / "__init__.py") == []
    assert check_file(BACKEND / REPOSITORIES / "base/repository.py") == []
    assert check_file(BACKEND / PROTOCOLS / "base.py") == []
    assert check_file(BACKEND / "lykke/infrastructure/unit_of_work.py") == []


def test_says_where_the_problem_is_and_what_the_rules_are(backend, capsys):
    file = backend / REPOSITORIES / "note.py"
    change(file, "    table = notes_tbl\n", "")

    assert main([str(file)]) == 1

    output = capsys.readouterr().out
    assert "backend/lykke/infrastructure/repositories/note.py:8: Set table" in output
    assert "backend/lykke/infrastructure/AGENTS.md" in output

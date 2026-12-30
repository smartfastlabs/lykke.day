"""Tests for the script that checks API routes against the project's patterns."""

from pathlib import Path

import pytest

from scripts.check_routes import BACKEND, check_file, main

ROUTES = """
from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends

from lykke.application.commands.note import CreateNoteCommand, CreateNoteHandler
from lykke.application.queries import GetNoteHandler, GetNoteQuery

router = APIRouter()


@router.get("/{uuid}", response_model=NoteSchema)
async def get_note(
    uuid: UUID,
    handler: Annotated[GetNoteHandler, Depends(create_query_handler(GetNoteHandler))],
) -> NoteSchema:
    return map_note_to_schema(await handler.handle(GetNoteQuery(note_id=uuid)))


@router.post("/", response_model=NoteSchema, status_code=status.HTTP_201_CREATED)
async def create_note(
    data: NoteCreateSchema,
    user: Annotated[UserEntity, Depends(get_current_user)],
    handler: Annotated[
        CreateNoteHandler, Depends(create_command_handler(CreateNoteHandler))
    ],
) -> NoteSchema:
    return map_note_to_schema(await handler.handle(CreateNoteCommand(data=data)))


@router.delete("/{uuid}", status_code=204)
async def delete_note(uuid: UUID) -> None: ...


@router.websocket("/live")
async def live_notes(
    websocket: WebSocket,
    handler: Annotated[
        GetNoteHandler, Depends(create_query_handler_websocket(GetNoteHandler))
    ],
) -> None: ...
"""


@pytest.fixture
def file(tmp_path: Path) -> Path:
    routers = tmp_path / "backend/lykke/presentation/api/routers"
    routers.mkdir(parents=True)
    (routers / "__init__.py").write_text(
        'router.include_router(\n    notes.router,\n    prefix="/notes",\n)\n'
    )
    return routers / "notes.py"


def check(file: Path, source: str) -> str:
    file.write_text(source)
    return "\n".join(problem for _, problem in check_file(file))


def test_accepts_routes_that_follow_the_patterns(file):
    assert check(file, ROUTES) == ""


@pytest.mark.parametrize(
    ("old", "new", "problem"),
    [
        ("async def get_note", "def get_note", "get_note must be async"),
        (") -> NoteSchema", ")", "get_note needs a return type"),
        (") -> NoteSchema", ") -> NoteEntity", "returns NoteEntity. Return a schema"),
        (") -> NoteSchema", ") -> dict[str, str]", "Return a schema"),
        (") -> NoteSchema", ") -> list[NoteSchema]", "but its response_model is"),
        (", response_model=NoteSchema", "", "Set response_model=NoteSchema"),
        ("status.HTTP_201_CREATED", "200", "so set status_code=201"),
        (", status_code=204", "", "so set status_code=204"),
        ("data: NoteCreateSchema", "data: NoteEntity", "data must be a schema"),
        ("router = APIRouter()", "admin_router = APIRouter()", "Include notes.admin_"),
        ("from uuid import UUID", "from uuid import (", "can't read this"),
        (
            "Depends(create_query_handler(GetNoteHandler))",
            "Depends(create_command_handler(GetNoteHandler))",
            "Depends(create_query_handler(GetNoteHandler))",
        ),
        (
            "Depends(create_command_handler(CreateNoteHandler))",
            "Depends(create_command_handler(OtherHandler))",
            "Depends(create_command_handler(CreateNoteHandler))",
        ),
        (
            "Depends(create_command_handler(CreateNoteHandler))",
            "Depends(_get_create_note_handler)",
            "Depends(create_command_handler(CreateNoteHandler))",
        ),
        (
            "create_query_handler_websocket(",
            "create_query_handler(",
            "Depends(create_query_handler_websocket(GetNoteHandler))",
        ),
        (
            "user: Annotated[UserEntity, Depends(get_current_user)]",
            "*, user: UserEntity = Depends(get_current_user)",
            "Write user as Annotated",
        ),
        (
            "user: Annotated[UserEntity, Depends(get_current_user)]",
            "repo: Annotated[NoteRepositoryReadOnlyProtocol, Depends(get_note_repo)]",
            "Routes don't read or write data themselves",
        ),
    ],
)
def test_reports_what_breaks_a_pattern(file, old, new, problem):
    assert old in ROUTES
    assert problem in check(file, ROUTES.replace(old, new, 1))


def test_public_routes_may_build_their_own_handlers(file):
    source = ROUTES.replace("@router.get", "@public_router.get").replace(
        "Depends(create_query_handler(GetNoteHandler))", "Depends(get_note_handler)"
    )
    assert check(file, source) == ""


def test_ignores_other_files():
    api = BACKEND / "lykke/presentation/api"
    assert check_file(api / "routers/__init__.py") == []
    assert check_file(api / "routers/dependencies/factories.py") == []
    assert check_file(api / "schemas/mappers.py") == []


def test_says_where_the_problem_is_and_what_the_rules_are(file, capsys):
    file.write_text(ROUTES.replace(", status_code=204", ""))

    assert main([str(file)]) == 1

    output = capsys.readouterr().out
    assert "backend/lykke/presentation/api/routers/notes.py:" in output
    assert "backend/lykke/presentation/AGENTS.md" in output

#!/usr/bin/env python3
"""
Check that repositories and their protocols follow the patterns in their AGENTS.md files.

    python -m scripts.check_repositories            # every repository and protocol
    python -m scripts.check_repositories FILE...    # only these files

Like check_handlers.py, it only reads the code, and the OpenCode plugin runs it whenever an
agent changes a repository or a protocol.

Exits with 1 if there are problems.
"""

import ast
import re
import sys
from collections.abc import Iterable, Iterator
from pathlib import Path

from scripts.check_handlers import (
    BACKEND,
    FunctionNode,
    Problem,
    base_name,
    parse,
    report,
    text,
)

PROTOCOLS = Path("lykke/application/repositories")
REPOSITORIES = Path("lykke/infrastructure/repositories")
QUERIES = Path("lykke/domain/value_objects/query.py")
TABLES = Path("lykke/infrastructure/database/tables")
BASE = "UserScopedBaseRepository"
FORBIDDEN = {
    PROTOCOLS: ("lykke.infrastructure", "lykke.presentation"),
    REPOSITORIES: ("lykke.presentation",),
}
WRITES = re.compile(
    r"(put|insert|delete|bulk_delete|apply|set|update|save|remove)(_|$)"
)
STATEMENTS = {"select", "insert", "pg_insert", "update", "delete"}


def locate(path: Path) -> tuple[Path, Path] | None:
    """Return the backend directory and which folder this is in, if it's checked."""
    if path.suffix != ".py" or path.name in ("__init__.py", "base.py"):
        return None
    for folder in FORBIDDEN:
        if path.parent.parts[-len(folder.parts) :] == folder.parts:
            return path.parents[len(folder.parts)], folder
    return None


def read(file: Path) -> ast.Module:
    """Return a file's syntax tree, or an empty one if there is none."""
    tree = parse(file) if file.is_file() else None
    return tree if isinstance(tree, ast.Module) else ast.Module([], [])


def classes(tree: ast.Module) -> dict[str, ast.ClassDef]:
    return {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}


def methods(cls: ast.ClassDef | None) -> dict[str, FunctionNode]:
    return {
        node.name: node
        for node in (cls.body if cls else [])
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    }


def values(cls: ast.ClassDef) -> dict[str, str]:
    """Return what a class sets, without the module it comes from."""
    found = {}
    for node in cls.body:
        targets = node.targets if isinstance(node, ast.Assign) else []
        if isinstance(node, ast.AnnAssign) and node.value:
            targets = [node.target]
        for target in targets:
            found[text(target)] = last(text(node.value))  # type: ignore[attr-defined]
    return found


def last(name: str) -> str:
    return name.rsplit(".", 1)[-1]


def parameters(base: ast.expr) -> list[str]:
    """Return the type parameters of a base class."""
    if not isinstance(base, ast.Subscript):
        return []
    inner = base.slice
    items = inner.elts if isinstance(inner, ast.Tuple) else [inner]
    return [last(text(item)) for item in items]


def is_exported(folder: Path, name: str) -> bool:
    file = folder / "__init__.py"
    return file.is_file() and f'"{name}"' in file.read_text()


def is_mentioned(file: Path, pattern: str) -> bool:
    return not file.is_file() or bool(re.search(pattern, file.read_text()))


def inherited(
    name: str, found: dict[str, ast.ClassDef], stop: str = ""
) -> list[ast.stmt]:
    """Return the body of a class and the bases it has in the same place."""
    if name == stop or name not in found:
        return []
    cls = found[name]
    bases = [
        node for base in cls.bases for node in inherited(base_name(base), found, stop)
    ]
    return [*bases, *cls.body]


def query_filters(backend: Path, query: str) -> list[str]:
    """Return the filters a query adds to those every query has."""
    body = inherited(query, classes(read(backend / QUERIES)), stop="BaseQuery")
    return [
        text(node.target)
        for node in body
        if isinstance(node, ast.AnnAssign)
        and not text(node.annotation).startswith("ClassVar")
    ]


def table_columns(backend: Path, table: str) -> list[str]:
    """Return the columns of a table, given the name of its `*_tbl`."""
    found: dict[str, ast.ClassDef] = {}
    model = ""
    for file in sorted((backend / TABLES).glob("*.py")):
        tree = read(file)
        found.update(classes(tree))
        for node in tree.body:
            if match := re.match(rf"{table}\b.*= (\w+)\.__table__", text(node)):
                model = match.group(1)
    columns = []
    for item in inherited(model, found):
        if isinstance(item, ast.Assign | ast.AnnAssign) and item.value:
            if re.match(r"(\w+\.)?(Column|mapped_column)\(", text(item.value)):
                target = (
                    item.targets[0] if isinstance(item, ast.Assign) else item.target
                )
                columns.append(text(target))
    return columns


def row_keys(statements: Iterable[ast.stmt]) -> tuple[set[str], set[str], bool]:
    """Return the keys a row always gets, those it may get, and if this is where it ends."""
    always: set[str] = set()
    maybe: set[str] = set()
    for node in statements:
        if isinstance(node, ast.Raise):
            return always, maybe, True
        if isinstance(node, ast.If):
            branches = [row_keys(node.body), row_keys(node.orelse)]
            maybe.update(*(branch[1] for branch in branches))
            going_on = [branch[0] for branch in branches if not branch[2]]
            if not going_on:
                return always, maybe | always, True
            always |= set.intersection(*going_on)
        elif isinstance(node, ast.For | ast.While | ast.With | ast.Try):
            keys = row_keys(node.body)
            maybe |= keys[1]
            if isinstance(node, ast.With | ast.Try):
                always |= keys[0]
        elif isinstance(node, ast.Assign | ast.AnnAssign | ast.Return):
            target = None
            if not isinstance(node, ast.Return):
                target = (
                    node.targets[0] if isinstance(node, ast.Assign) else node.target
                )
            if isinstance(target, ast.Subscript):
                if (
                    isinstance(target.slice, ast.Constant)
                    and text(target.value) == "row"
                ):
                    always.add(str(target.slice.value))
            elif isinstance(node.value, ast.Dict) and text(target) in (
                "row",
                "nothing",
            ):
                for key in node.value.keys:
                    always.add(
                        str(key.value) if isinstance(key, ast.Constant) else "**"
                    )
            if isinstance(node, ast.Return):
                return always, maybe | always, True
    return always, maybe | always, False


def check_row(cls: ast.ClassDef, columns: list[str]) -> Iterator[Problem]:
    function = methods(cls).get("entity_to_row")
    if function is None:
        yield cls.lineno, f"{cls.name} needs entity_to_row(), or it can't save anything."
        return
    if "staticmethod" not in map(text, function.decorator_list):
        yield function.lineno, "entity_to_row() must be a @staticmethod."

    always, maybe, _ = row_keys(function.body)
    for key in sorted(maybe - always):
        yield (
            function.lineno,
            f"entity_to_row() only sets {key} in some cases. put() skips columns that "
            "aren't in the row, so clearing it wouldn't be saved. Always set it, to None "
            "or [] if it's empty.",
        )
    # A row that is put together some other way can't be compared.
    if "**" not in maybe and maybe:
        for column in columns:
            if column not in maybe:
                yield (
                    function.lineno,
                    f"entity_to_row() doesn't set the column {column}, so it's never saved.",
                )


def check_query(cls: ast.ClassDef, backend: Path, query: str) -> Iterator[Problem]:
    function = methods(cls).get("build_query")
    body = text(function) if function else ""
    line = function.lineno if function else cls.lineno
    if function and "super().build_query(" not in body:
        yield line, "build_query() must start from super().build_query(query)."
    if "user_id ==" in body or "== self.user_id" in body:
        yield line, "build_query() already filters by user, so leave user_id out."
    for name in query_filters(backend, query):
        if not re.search(rf"\bquery\.{name}\b", body):
            yield (
                line,
                f"build_query() ignores {query}.{name}, so searching and deleting with "
                "it would match too much. Add the filter.",
            )


def check_scope(function: FunctionNode) -> Iterator[Problem]:
    """Check that a method with its own SQL only reaches the user's data."""
    calls = {
        text(node.func) for node in ast.walk(function) if isinstance(node, ast.Call)
    }
    own_sql = calls & STATEMENTS or any(
        call.endswith("._get_connection") for call in calls
    )
    if own_sql and not re.search(r"self\.(user_id|_apply_user_scope)", text(function)):
        yield (
            function.lineno,
            f"{function.name}() has its own SQL, but doesn't limit it to the user. Use "
            "self._apply_user_scope(), _apply_user_scope_to_mutate() or self.user_id.",
        )


def check_registered(
    cls: ast.ClassDef, backend: Path, entity: str
) -> Iterator[Problem]:
    infrastructure = backend / "lykke/infrastructure"
    made = rf"\b{cls.name}\(user="
    for file, pattern, problem in (
        (
            backend / "lykke/application/unit_of_work.py",
            rf"_ro_repo: {cls.name}ReadOnlyProtocol\b",
            f"Add its {cls.name}ReadOnlyProtocol to ReadOnlyRepositories",
        ),
        (
            infrastructure / "repository_factories.py",
            made,
            f"Make {cls.name} in SqlAlchemyReadOnlyRepositories",
        ),
        (
            infrastructure / "unit_of_work.py",
            made,
            f"Make {cls.name} in SqlAlchemyUnitOfWork",
        ),
        (
            infrastructure / "unit_of_work.py",
            rf"\b{entity}: ",
            f"Add {entity} to the entities SqlAlchemyUnitOfWork can save",
        ),
    ):
        if not is_mentioned(file, pattern):
            yield cls.lineno, f"{problem} ({file.relative_to(backend)})."


def check_repository(file: Path, tree: ast.Module, backend: Path) -> Iterator[Problem]:
    found = [name for name in classes(tree) if name.endswith("Repository")]
    if not found:
        yield 1, f"{file.name} needs a class that ends in Repository."
    for name in found:
        cls = classes(tree)[name]
        base = next((item for item in cls.bases if base_name(item) == BASE), None)
        if base is None:
            yield cls.lineno, f"{name} must extend {BASE}[Entity, Query]."
            continue

        entity, query = [*parameters(base), "", ""][:2]
        settings = values(cls)
        for setting, expected in (("Object", entity), ("QueryClass", query)):
            if settings.get(setting) != expected:
                yield cls.lineno, f"Set {setting} = {expected} on {name}, like its base."
        if "table" not in settings:
            yield cls.lineno, f"Set table on {name}."

        yield from check_row(cls, table_columns(backend, settings.get("table", "")))
        yield from check_query(cls, backend, query)
        for function in methods(cls).values():
            yield from check_scope(function)
        to_entity = methods(cls).get("row_to_entity")
        if to_entity and "classmethod" not in map(text, to_entity.decorator_list):
            yield to_entity.lineno, "row_to_entity() must be a @classmethod."

        if not is_exported(file.parent, name):
            yield cls.lineno, f"Export {name} from repositories/__init__.py."
        yield from check_registered(cls, backend, entity)

        protocols = classes(read(backend / PROTOCOLS / f"{file.stem}_repository.py"))
        if not protocols:
            yield (
                cls.lineno,
                f"{name} needs protocols in {PROTOCOLS}/{file.stem}_repository.py.",
            )
        for protocol in protocols.values():
            expected = values(protocol).get("Query", query)
            if expected != query:
                yield cls.lineno, f"{name} uses {query}, but its protocols use {expected}."
            for method in missing(protocol, cls, backend):
                yield cls.lineno, f"{name} doesn't have {protocol.name}.{method}()."


def missing(
    protocol: ast.ClassDef, repository: ast.ClassDef, backend: Path
) -> list[str]:
    """Return the methods of a protocol that its repository doesn't have."""
    base = classes(read(backend / REPOSITORIES / "base/repository.py")).get(BASE)
    available = methods(repository).keys() | methods(base).keys()
    return [name for name in methods(protocol) if name not in available]


def check_protocols(file: Path, tree: ast.Module, backend: Path) -> Iterator[Problem]:
    entities = {}
    for kind in ("ReadOnly", "ReadWrite"):
        suffix = f"Repository{kind}Protocol"
        name = next((item for item in classes(tree) if item.endswith(suffix)), None)
        if name is None:
            yield 1, f"{file.name} needs a class that ends in {suffix}."
            continue
        cls = classes(tree)[name]
        parent = f"{kind}RepositoryProtocol"
        base = next((item for item in cls.bases if base_name(item) == parent), None)
        if base is None or not parameters(base):
            yield cls.lineno, f"{name} must extend {parent}[Entity]."
        else:
            entities[kind] = parameters(base)[0]
        if not is_exported(file.parent, name):
            yield cls.lineno, f"Export {name} from repositories/__init__.py."

        for function in methods(cls).values():
            line, method = function.lineno, function.name
            if not isinstance(function, ast.AsyncFunctionDef):
                yield line, f"{method}() must be async."
            if not all(is_placeholder(node) for node in function.body):
                yield line, f"{method}() has code. Protocols only describe methods."
            if kind == "ReadOnly" and WRITES.match(method):
                yield line, f"{method}() writes, so it belongs in the ReadWrite protocol."

        repositories = read(
            backend / REPOSITORIES / file.name.replace("_repository", "")
        )
        repository = classes(repositories).get(name.removesuffix(f"{kind}Protocol"))
        if repository:
            for method in missing(cls, repository, backend):
                line = methods(cls)[method].lineno
                yield line, f"{repository.name} doesn't have {method}() yet."
    if len(set(entities.values())) > 1:
        yield 1, f"The protocols are for different entities: {', '.join(entities.values())}."


def is_placeholder(node: ast.stmt) -> bool:
    """Whether this is a docstring, `...` or `pass`."""
    return isinstance(node, ast.Pass) or (
        isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
    )


def check_imports(tree: ast.Module, layers: tuple[str, ...]) -> Iterator[Problem]:
    for node in ast.walk(tree):
        names = (
            [item.name for item in node.names] if isinstance(node, ast.Import) else []
        )
        if isinstance(node, ast.ImportFrom) and not node.level:
            names = [node.module or ""]
        for name in names:
            if f"{name}.".startswith(tuple(f"{layer}." for layer in layers)):
                yield node.lineno, f"This layer can't import {name}."  # type: ignore[attr-defined]


def check_file(file: Path) -> list[Problem]:
    """Return the line and description of every problem in a repository or protocol."""
    located = locate(file)
    if located is None:
        return []
    backend, folder = located
    tree = parse(file)
    if not isinstance(tree, ast.Module):
        return [tree]
    check = check_protocols if folder == PROTOCOLS else check_repository
    problems = [*check_imports(tree, FORBIDDEN[folder]), *check(file, tree, backend)]
    return sorted(set(problems))


def rules(folder: Path) -> str:
    return (
        f"backend/{PROTOCOLS if folder == PROTOCOLS else REPOSITORIES.parent}/AGENTS.md"
    )


def main(arguments: list[str]) -> int:
    files = [Path(item).resolve() for item in arguments] or [
        file for folder in FORBIDDEN for file in sorted((BACKEND / folder).glob("*.py"))
    ]
    return report(
        (located[0], file, check_file(file), rules(located[1]))
        for file in files
        if file.is_file() and (located := locate(file))
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

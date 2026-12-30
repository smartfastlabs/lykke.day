#!/usr/bin/env python3
"""
Check that command and query handlers follow the patterns in their AGENTS.md files.

    python -m scripts.check_handlers            # every handler
    python -m scripts.check_handlers FILE...    # only these files

It only reads the code, so it needs nothing installed. The OpenCode plugin in
.opencode/plugins/handler-patterns runs it whenever an agent changes a handler.

Exits with 1 if there are problems.
"""

import ast
import sys
from collections.abc import Iterable, Iterator
from dataclasses import dataclass
from pathlib import Path

BACKEND = Path(__file__).resolve().parent.parent
FORBIDDEN_LAYERS = ("lykke.infrastructure", "lykke.presentation")
UNTYPED = {"dict", "tuple", "Any", "object"}

FunctionNode = ast.FunctionDef | ast.AsyncFunctionDef
Problem = tuple[int, str]


@dataclass(frozen=True)
class Kind:
    """What differs between commands and queries."""

    message: str  # The base class, and the suffix of the class with the input
    argument: str  # What handle() calls its input
    rules: str

    @property
    def base(self) -> str:
        return f"Base{self.message}Handler"

    @property
    def plain_base(self) -> str:
        return f"{self.message}Handler"


KINDS = {
    "commands": Kind(
        "Command", "command", "backend/lykke/application/commands/AGENTS.md"
    ),
    "queries": Kind("Query", "query", "backend/lykke/application/queries/AGENTS.md"),
}


def locate(path: Path) -> tuple[Path, str] | None:
    """Return the backend directory and `commands` or `queries`, if handlers go here."""
    if path.suffix != ".py" or path.name in ("__init__.py", "base.py"):
        return None
    for folder in path.parents:
        if folder.name in KINDS and folder.parent.parts[-2:] == (
            "lykke",
            "application",
        ):
            return folder.parents[2], folder.name
    return None


def parse(file: Path) -> ast.Module | Problem:
    """Return the file's syntax tree, or why it has none."""
    try:
        return ast.parse(file.read_text())
    except SyntaxError as error:
        version = ".".join(map(str, sys.version_info[:2]))
        return error.lineno or 1, f"Python {version} can't read this: {error.msg}."


def text(node: ast.AST | None) -> str:
    """Return a type as written, without the quotes of forward references."""
    if node is None:
        return "nothing"
    return ast.unparse(node).replace("'", "").replace('"', "")


def base_name(node: ast.expr) -> str:
    """Return the name of a base class, without its type parameters."""
    return text(node.value if isinstance(node, ast.Subscript) else node)


def is_self_attribute(node: ast.AST) -> bool:
    return (
        isinstance(node, ast.Attribute)
        and isinstance(node.value, ast.Name)
        and node.value.id == "self"
    )


def annotations(cls: ast.ClassDef) -> dict[str, ast.AnnAssign]:
    return {
        item.target.id: item
        for item in cls.body
        if isinstance(item, ast.AnnAssign) and isinstance(item.target, ast.Name)
    }


def runtime_nodes(node: ast.AST) -> Iterator[ast.AST]:
    """Walk everything except what only type checkers read."""
    for child in ast.iter_child_nodes(node):
        if isinstance(child, ast.If) and text(child.test).endswith("TYPE_CHECKING"):
            for other in child.orelse:
                yield other
                yield from runtime_nodes(other)
            continue
        yield child
        yield from runtime_nodes(child)


def find_class(
    name: str, file: Path, tree: ast.Module, backend: Path
) -> tuple[ast.ClassDef, Path, ast.Module] | None:
    """Find a class in this module, or follow the import it comes from."""
    for node in tree.body:
        if isinstance(node, ast.ClassDef) and node.name == name:
            return node, file, tree
    for item in ast.walk(tree):
        if not isinstance(item, ast.ImportFrom):
            continue
        for alias in item.names:
            if (alias.asname or alias.name) != name:
                continue
            folder = file.parents[item.level - 1] if item.level else backend
            target = folder.joinpath(*(item.module or "").split("."))
            for source in (target.with_suffix(".py"), target / "__init__.py"):
                if source.is_file() and source != file:
                    source_tree = ast.parse(source.read_text())
                    return find_class(alias.name, source, source_tree, backend)
    return None


def declared_names(
    cls: ast.ClassDef, file: Path, tree: ast.Module, backend: Path
) -> set[str] | None:
    """Return what a class and its bases declare. None if a base can't be found."""
    names = set(annotations(cls))
    for base in cls.bases:
        if base_name(base) in {"ABC", "Generic", "Protocol", "object"}:
            continue
        found = find_class(base_name(base), file, tree, backend)
        inherited = declared_names(*found, backend) if found else None
        if inherited is None:
            return None
        names |= inherited
    return names


def is_untyped(node: ast.expr | None) -> bool:
    """Whether a return type says too little: a tuple, a dict, or a list of those."""
    if isinstance(node, ast.BinOp):
        return is_untyped(node.left) or is_untyped(node.right)
    if isinstance(node, ast.Subscript) and text(node.value) == "list":
        return is_untyped(node.slice)
    name = base_name(node) if node else ""
    return name in UNTYPED or name == "list"


def is_pass_through(init: FunctionNode) -> bool:
    """Whether a constructor only hands its own arguments to the base class."""
    body = [
        item
        for item in init.body
        if not (isinstance(item, ast.Expr) and isinstance(item.value, ast.Constant))
    ]
    if len(body) != 1 or not isinstance(body[0], ast.Expr):
        return False
    call = body[0].value
    if not isinstance(call, ast.Call) or text(call.func) != "super().__init__":
        return False
    return all(isinstance(value, ast.Name) for value in call.args) and all(
        isinstance(item.value, ast.Name) and item.arg in (item.value.id, None)
        for item in call.keywords
    )


def check_module(tree: ast.Module) -> Iterator[Problem]:
    for node in runtime_nodes(tree):
        modules: list[str] = []
        if isinstance(node, ast.ImportFrom) and node.module and not node.level:
            modules = [node.module]
            if node.module == "lykke":
                modules = [f"lykke.{alias.name}" for alias in node.names]
        elif isinstance(node, ast.Import):
            modules = [alias.name for alias in node.names]
        for module in modules:
            if module.startswith(FORBIDDEN_LAYERS):
                yield (
                    getattr(node, "lineno", 1),
                    f"Imports {module}. The application layer can't depend on it; "
                    "use a protocol from application/repositories or gateways.",
                )

        if isinstance(node, ast.ClassDef):
            for decorator in node.decorator_list:
                written = text(decorator)
                if (
                    written.split("(")[0].endswith("dataclass")
                    and "frozen=True" not in written
                ):
                    yield node.lineno, f"{node.name} must be @dataclass(frozen=True)."


def check_message(
    name: str, handler: ast.ClassDef, classes: dict[str, ast.ClassDef], kind: Kind
) -> Iterator[Problem]:
    """Check the class that holds the handler's input."""
    expected = handler.name.removesuffix("Handler") + kind.message
    if name != expected:
        yield (
            handler.lineno,
            f"{handler.name} handles {name}. Name them as a pair, such as {expected}.",
        )
    message = classes.get(name)
    if message is None:
        yield handler.lineno, f"Define {name} in the same file as {handler.name}."
        return
    if kind.message not in [base_name(base) for base in message.bases]:
        yield message.lineno, f"{name} must extend {kind.message}."
    if not message.decorator_list:
        yield message.lineno, f"{name} must be @dataclass(frozen=True)."


def check_handle(
    handler: ast.ClassDef,
    method: FunctionNode | None,
    parameters: list[ast.expr] | None,
    kind: Kind,
) -> Iterator[Problem]:
    if method is None:
        yield (
            handler.lineno,
            f"{handler.name} needs `async def handle(self, {kind.argument}: ...)`.",
        )
        return
    line = method.lineno
    if not isinstance(method, ast.AsyncFunctionDef):
        yield line, "handle() must be async."

    arguments = [*method.args.posonlyargs, *method.args.args][1:]
    if [item.arg for item in arguments] != [kind.argument] or method.args.kwonlyargs:
        yield line, f"handle() must take only self and `{kind.argument}`."
    elif parameters and text(arguments[0].annotation) != text(parameters[0]):
        yield (
            line,
            f"handle() takes {text(arguments[0].annotation)}, but the class says "
            f"{text(parameters[0])}.",
        )

    if method.returns is None:
        yield line, "handle() needs a return type."
        return
    if parameters and text(method.returns) != text(parameters[1]):
        yield (
            line,
            f"handle() returns {text(method.returns)}, but the class says "
            f"{text(parameters[1])}.",
        )
    if is_untyped(method.returns):
        yield (
            line,
            f"handle() returns {text(method.returns)}. Return an entity, a value "
            "object or a frozen result dataclass.",
        )


def check_dependencies(
    handler: ast.ClassDef, file: Path, tree: ast.Module, backend: Path
) -> Iterator[Problem]:
    for name, item in annotations(handler).items():
        if name.endswith("_repo") and not text(item.annotation).endswith(
            "ReadOnlyProtocol"
        ):
            yield (
                item.lineno,
                f"{name} must be typed as a ...RepositoryReadOnlyProtocol, "
                f"not {text(item.annotation)}.",
            )

    declared = declared_names(handler, file, tree, backend)
    if declared is None:
        return
    reported: set[str] = set()
    for node in ast.walk(handler):
        if (
            isinstance(node, ast.Attribute)
            and is_self_attribute(node)
            and node.attr.endswith("_ro_repo")
            and node.attr not in declared | reported
        ):
            reported.add(node.attr)
            yield (
                node.lineno,
                f"self.{node.attr} isn't declared, so it won't be wired. Add "
                f"`{node.attr}: ...RepositoryReadOnlyProtocol` to {handler.name}.",
            )


def check_unit_of_work(handler: ast.ClassDef, kind: Kind) -> Iterator[Problem]:
    # Only the usual base class has new_uow().
    has_new_uow = kind.base in [base_name(base) for base in handler.bases]
    for node in ast.walk(handler):
        if not (isinstance(node, ast.Attribute) and is_self_attribute(node)):
            continue
        if kind.message == "Query" and node.attr in ("new_uow", "_uow_factory"):
            yield (
                node.lineno,
                "Queries only read. Use self.*_ro_repo instead of a unit of work, "
                "or make this a command.",
            )
        elif node.attr == "_uow_factory" and has_new_uow:
            yield node.lineno, "Use self.new_uow() instead of self._uow_factory."


def check_handler(
    handler: ast.ClassDef,
    file: Path,
    tree: ast.Module,
    backend: Path,
    kind: Kind,
) -> Iterator[Problem]:
    classes = {node.name: node for node in tree.body if isinstance(node, ast.ClassDef)}
    methods = {
        node.name: node
        for node in handler.body
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef)
    }
    if not handler.name.endswith("Handler"):
        yield handler.lineno, f"{handler.name} must be named ...Handler."

    # Signing in happens before there is a user, which the usual base class needs.
    allowed = {kind.base}
    if file.parent.name == "auth":
        allowed.add(kind.plain_base)
    base = next((item for item in handler.bases if base_name(item) in allowed), None)
    parameters: list[ast.expr] | None = None
    if isinstance(base, ast.Subscript) and isinstance(base.slice, ast.Tuple):
        parameters = base.slice.elts
    if parameters is None or len(parameters) != 2:
        parameters = None
        yield (
            handler.lineno,
            f"{handler.name} must extend {kind.base}[<{kind.message}>, <Result>].",
        )
    else:
        yield from check_message(text(parameters[0]), handler, classes, kind)

    yield from check_handle(handler, methods.get("handle"), parameters, kind)
    yield from check_dependencies(handler, file, tree, backend)
    yield from check_unit_of_work(handler, kind)

    init = methods.get("__init__")
    if init and is_pass_through(init):
        yield init.lineno, "Remove __init__; it only passes its arguments on."

    package = file.parent / "__init__.py"
    exported = {
        alias.asname or alias.name
        for node in ast.walk(
            ast.parse(package.read_text() if package.is_file() else "")
        )
        if isinstance(node, ast.ImportFrom)
        for alias in node.names
    }
    if handler.name not in exported:
        yield (
            handler.lineno,
            f"Export {handler.name} from {file.parent.name}/__init__.py.",
        )


def check_file(file: Path) -> list[Problem]:
    """Return the line and description of every problem in a handler file."""
    located = locate(file)
    if located is None:
        return []
    backend, folder = located
    kind = KINDS[folder]
    tree = parse(file)
    if not isinstance(tree, ast.Module):
        return [tree]

    problems = list(check_module(tree))
    classes = [node for node in tree.body if isinstance(node, ast.ClassDef)]
    handlers = [
        node
        for node in classes
        if node.name.endswith("Handler")
        or any(
            base_name(base).endswith(("CommandHandler", "QueryHandler"))
            for base in node.bases
        )
    ]
    for handler in handlers:
        problems += check_handler(handler, file, tree, backend, kind)
    if not handlers:
        problems += [
            (node.lineno, f"{node.name} has no handler in this file.")
            for node in classes
            if kind.message in [base_name(base) for base in node.bases]
        ]
    return sorted(set(problems))


def report(results: Iterable[tuple[Path, Path, list[Problem], str]]) -> int:
    """Print the problems of each file, given its backend directory and where its rules are."""
    broken = set()
    for backend, file, problems, rules in results:
        for line, problem in problems:
            broken.add(rules)
            print(f"{file.relative_to(backend.parent)}:{line}: {problem}")
    if broken:
        print(f"\nThe patterns are described in {' and '.join(sorted(broken))}.")
    return 1 if broken else 0


def main(arguments: list[str]) -> int:
    application = BACKEND / "lykke" / "application"
    files = [Path(item).resolve() for item in arguments] or [
        file for name in KINDS for file in sorted((application / name).rglob("*.py"))
    ]
    return report(
        (located[0], file, check_file(file), KINDS[located[1]].rules)
        for file in files
        if file.is_file() and (located := locate(file))
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

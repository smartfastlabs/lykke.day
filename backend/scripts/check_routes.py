#!/usr/bin/env python3
"""
Check that API routes follow the patterns in lykke/presentation/AGENTS.md.

    python -m scripts.check_routes            # every route
    python -m scripts.check_routes FILE...    # only these files

Like check_handlers.py, it only reads the code, and the OpenCode plugin runs it whenever an
agent changes a router.

Exits with 1 if there are problems.
"""

import ast
import re
import sys
from collections.abc import Iterator
from pathlib import Path

from scripts.check_handlers import (
    BACKEND,
    FunctionNode,
    Problem,
    base_name,
    is_untyped,
    parse,
    report,
    text,
)

RULES = "backend/lykke/presentation/AGENTS.md"
ROUTERS = ("lykke", "presentation", "api", "routers")
METHODS = {"get", "post", "put", "patch", "delete", "websocket"}
DATA_ACCESS = re.compile(r"\w*(?:Repository|Repositories|UnitOfWork)\w*")


def locate(path: Path) -> Path | None:
    """Return the backend directory, if this is a file with routes."""
    if path.suffix != ".py" or path.name == "__init__.py":
        return None
    return path.parents[4] if path.parent.parts[-4:] == ROUTERS else None


def route_decorator(function: FunctionNode) -> ast.Call | None:
    """Return the `@router.get(...)` of a route."""
    for item in function.decorator_list:
        if (
            isinstance(item, ast.Call)
            and isinstance(item.func, ast.Attribute)
            and item.func.attr in METHODS
            and text(item.func.value).endswith("router")
        ):
            return item
    return None


def handler_kinds(tree: ast.Module) -> dict[str, str]:
    """Return whether each imported handler is a `command` or a `query`."""
    kinds = {}
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module:
            for folder, kind in (("commands", "command"), ("queries", "query")):
                if f"{node.module}.".startswith(f"lykke.application.{folder}."):
                    kinds.update(
                        {item.asname or item.name: kind for item in node.names}
                    )
    return kinds


def check_dependency(
    parameter: ast.arg, default: ast.expr | None, method: str, kinds: dict[str, str]
) -> Iterator[Problem]:
    line, annotation = parameter.lineno, parameter.annotation
    if default is not None and text(default).startswith("Depends("):
        yield line, f"Write {parameter.arg} as Annotated[..., Depends(...)]."

    written = text(annotation)
    if access := DATA_ACCESS.search(written):
        yield (
            line,
            f"{parameter.arg} gives the route {access.group()}. Routes don't read or "
            "write data themselves; do it in a query or command handler.",
        )

    if not (
        isinstance(annotation, ast.Subscript) and base_name(annotation) == "Annotated"
    ):
        if annotation is not None and base_name(annotation).endswith("Entity"):
            yield line, f"{parameter.arg} must be a schema, not {written}."
        return

    parts = annotation.slice.elts if isinstance(annotation.slice, ast.Tuple) else []
    handler = text(parts[0]) if parts else ""
    if not handler.endswith("Handler"):
        return
    kind = kinds.get(handler, "(?:command|query)")
    suffix = "_websocket" if method == "websocket" else ""
    expected = rf"Depends\(create_{kind}_handler{suffix}\({re.escape(handler)}\)\)"
    if not any(re.fullmatch(expected, text(item)) for item in parts[1:]):
        name = kinds.get(handler, "command")
        yield (
            line,
            f"Get {handler} with Depends(create_{name}_handler{suffix}({handler})).",
        )


def check_response(function: FunctionNode, decorator: ast.Call) -> Iterator[Problem]:
    """Check the return type and status code."""
    line = function.lineno
    method = text(decorator.func).rsplit(".", 1)[-1]
    options = {item.arg: item.value for item in decorator.keywords}
    code = re.search(r"\d{3}", text(options.get("status_code")))
    status = code.group() if code else "200"

    if function.returns is None:
        yield line, f"{function.name} needs a return type."
        return
    returns = text(function.returns)
    if returns == "None":
        if method == "delete" and status != "204":
            yield line, f"{function.name} returns nothing, so set status_code=204."
        return
    if is_untyped(function.returns) or re.search(r"\w+Entity\b", returns):
        yield line, f"{function.name} returns {returns}. Return a schema instead."
    elif "response_model" not in options:
        yield line, f"Set response_model={returns} on {function.name}."
    elif text(options["response_model"]) != returns:
        yield (
            line,
            f"{function.name} returns {returns}, but its response_model is "
            f"{text(options['response_model'])}.",
        )
    if method == "post" and function.name.startswith("create_") and status != "201":
        yield line, f"{function.name} creates something, so set status_code=201."


def check_route(
    function: FunctionNode, decorator: ast.Call, kinds: dict[str, str]
) -> Iterator[Problem]:
    assert isinstance(decorator.func, ast.Attribute)
    method = decorator.func.attr
    if not isinstance(function, ast.AsyncFunctionDef):
        yield function.lineno, f"{function.name} must be async."

    # Nobody is signed in yet on public routes, and the usual dependencies need a user.
    if text(decorator.func.value) != "public_router":
        arguments = function.args
        positional = [*arguments.posonlyargs, *arguments.args]
        missing = [None] * (len(positional) - len(arguments.defaults))
        for parameter, default in [
            *zip(positional, [*missing, *arguments.defaults], strict=True),
            *zip(arguments.kwonlyargs, arguments.kw_defaults, strict=True),
        ]:
            yield from check_dependency(parameter, default, method, kinds)

    if method != "websocket":
        yield from check_response(function, decorator)


def check_registered(file: Path, tree: ast.Module) -> Iterator[Problem]:
    """Check that the API includes the routers that this file makes."""
    package = file.parent / "__init__.py"
    included = package.read_text() if package.is_file() else ""
    for node in tree.body:
        if not (
            isinstance(node, ast.Assign) and text(node.value).startswith("APIRouter(")
        ):
            continue
        for target in node.targets:
            name = f"{file.stem}.{text(target)}"
            if not re.search(rf"include_router\(\s*{re.escape(name)}\b", included):
                yield node.lineno, f"Include {name} in routers/__init__.py."


def check_file(file: Path) -> list[Problem]:
    """Return the line and description of every problem in a file with routes."""
    if locate(file) is None:
        return []
    tree = parse(file)
    if not isinstance(tree, ast.Module):
        return [tree]
    kinds = handler_kinds(tree)
    problems = list(check_registered(file, tree))
    for node in tree.body:
        if isinstance(node, ast.FunctionDef | ast.AsyncFunctionDef):
            if decorator := route_decorator(node):
                problems += check_route(node, decorator, kinds)
    return sorted(set(problems))


def main(arguments: list[str]) -> int:
    routers = BACKEND.joinpath(*ROUTERS)
    files = [Path(item).resolve() for item in arguments] or sorted(routers.glob("*.py"))
    return report(
        (root, file, check_file(file), RULES)
        for file in files
        if file.is_file() and (root := locate(file))
    )


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))

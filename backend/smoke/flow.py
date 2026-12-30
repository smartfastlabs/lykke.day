"""Reading a flow: its steps in flow.md, and its data and checks in flow.py."""

import importlib.util
import re
from collections.abc import Awaitable, Callable
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from types import ModuleType
from typing import Any
from zoneinfo import ZoneInfo

FLOWS = Path(__file__).parent / "flows"
VIEWPORTS = {"phone": (390, 844), "kiosk": (1280, 800)}


@dataclass(frozen=True)
class Flow:
    """What to test, and the moment it starts."""

    name: str
    starts_at: datetime
    viewport: tuple[int, int]
    text: str
    steps: list[int]

    @property
    def timezone(self) -> str:
        return str(self.starts_at.tzinfo)

    @property
    def path(self) -> Path:
        return FLOWS / self.name


def list_flows() -> list[str]:
    return sorted(path.parent.name for path in FLOWS.glob("*/flow.md"))


def load_flow(name: str) -> Flow:
    """Read flow.md, and complain about anything that would go wrong later."""
    path = FLOWS / name / "flow.md"
    if not path.exists():
        raise ValueError(f"No flow named {name}. There are: {', '.join(list_flows())}")
    match = re.match(r"---\n(.*?)\n---\n(.*)", path.read_text(), re.DOTALL)
    if match is None:
        raise ValueError(f"{path} should start with settings between --- lines")
    header, text = match.groups()
    values = dict(line.split(": ", 1) for line in header.splitlines() if line.strip())
    steps = [int(number) for number in re.findall(r"^(\d+)\. ", text, re.MULTILINE)]
    if steps != list(range(1, len(steps) + 1)) or not steps:
        raise ValueError(f"{path} should have steps numbered 1, 2, 3...")
    return Flow(
        name=name,
        starts_at=datetime.fromisoformat(values["starts_at"]).replace(
            tzinfo=ZoneInfo(values["timezone"])
        ),
        viewport=VIEWPORTS[values.get("viewport", "phone")],
        text=text.strip(),
        steps=steps,
    )


def load_code(flow: Flow) -> ModuleType:
    """Import the flow's flow.py. Folder names have dashes, so `import` can't."""
    spec = importlib.util.spec_from_file_location(
        f"smoke_flow_{flow.name.replace('-', '_')}", flow.path / "flow.py"
    )
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def find_event(code: ModuleType, name: str) -> Callable[[Any], Awaitable[None]]:
    """Find what `do <name>` runs: any other public async function in flow.py."""
    events: dict[str, Callable[[Any], Awaitable[None]]] = {
        key.replace("_", "-"): value
        for key, value in vars(code).items()
        if callable(value)
        and getattr(value, "__module__", None) == code.__name__
        and key not in {"seed", "check"}
        and not key.startswith("_")
    }
    if name not in events:
        raise ValueError(f"No event named {name}. There are: {', '.join(events)}")
    return events[name]

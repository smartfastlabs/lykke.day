"""Commands for running a smoke test flow."""

import argparse
import json
import os
import socket
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from .browser import DEVICES
from .database import BACKEND, create_database
from .flow import list_flows, load_flow
from .frontend import build_frontend

RUNS = Path(__file__).parent / ".runs"
CURRENT = RUNS / "current.json"
_START_SECONDS = 60
_COMMAND_SECONDS = 100


def _post(url: str, data: dict[str, object] | None = None) -> str:
    request = Request(
        url,
        data=json.dumps(data or {}).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urlopen(request, timeout=_COMMAND_SECONDS) as response:
            return str(response.read().decode())
    except HTTPError as error:
        sys.exit(error.read().decode())
    except TimeoutError:
        sys.exit("Lykke stopped responding. See server.log in the last run.")
    except URLError, ConnectionError:
        sys.exit("No flow is running. See server.log in the last run, or start one.")


def _control_url() -> str:
    if not CURRENT.exists():
        sys.exit("No flow is running. Start one with `start <flow>`.")
    return f"http://127.0.0.1:{json.loads(CURRENT.read_text())['control_port']}"


def _is_listening(port: int) -> bool:
    with socket.socket() as probe:
        return probe.connect_ex(("127.0.0.1", port)) == 0


def _is_alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
    except OSError:
        return False
    return True


def _free_port() -> int:
    with socket.socket() as probe:
        probe.bind(("127.0.0.1", 0))
        return int(probe.getsockname()[1])


def start(flow_name: str) -> None:
    """Prepare a run and leave it running in the background."""
    flow = load_flow(flow_name)
    run_dir = RUNS / f"{flow_name}-{datetime.now():%Y%m%d-%H%M%S}"
    run_dir.mkdir(parents=True)
    port, control_port = _free_port(), _free_port()
    _claim(flow_name, run_dir, control_port)
    try:
        _start_server(flow_name, run_dir, port, control_port)
    except BaseException:
        CURRENT.unlink()
        raise
    print(f"{flow.text}\n\n---\nRun: {run_dir}\n")
    print(_post(f"{_control_url()}/command/look"))


def _claim(flow_name: str, run_dir: Path, control_port: int) -> None:
    """Make this the one run that other commands are about."""
    if CURRENT.exists():
        current = json.loads(CURRENT.read_text())
        if _is_alive(current["starter"]) or _is_listening(current["control_port"]):
            sys.exit(
                f"{current['flow']} is still running. `finish` or `stop` it first."
            )
        CURRENT.unlink()
    claim = {
        "flow": flow_name,
        "control_port": control_port,
        "run_dir": str(run_dir),
        # Only alive until the run listens to its port.
        "starter": os.getpid(),
    }
    # "x" fails if another start got here first.
    with CURRENT.open("x") as file:
        json.dump(claim, file)


def _start_server(flow_name: str, run_dir: Path, port: int, control_port: int) -> None:
    frontend = build_frontend()
    data_dir = run_dir / "data"
    create_database(data_dir)
    environment = {
        **os.environ,
        # There is no such file, so only what's below counts. The app keeps its own
        # scheduler off when the name ends like this.
        "ENV_FILE": str(run_dir / ".env.test"),
        "DATA_DIR": str(data_dir),
        "API_PREFIX": "/api",
        # As if other devices can open it too. Without that, there are no QR codes.
        "WEB_DOMAIN": f"http://lykke.test:{port}",
        "SMOKE_FRONTEND": str(frontend),
        # Like a new install, Lykke makes its own.
        "VAPID_SECRET_KEY": "",
        "VAPID_PUBLIC_KEY": "",
        "BRAIN_DUMP_ENCRYPTION_KEY": "",
        # Whatever is set on this machine, nothing leaves it.
        "ANTHROPIC_API_KEY": "",
        "OPENAI_API_KEY": "",
        "SENTRY_DSN": "",
    }
    log_path = run_dir / "server.log"
    with log_path.open("w") as log:
        process = subprocess.Popen(
            [
                *(sys.executable, "-W", "ignore", "-m", "smoke.server"),
                *(flow_name, str(run_dir), str(port), str(control_port)),
            ],
            cwd=BACKEND,
            env=environment,
            stdout=log,
            stderr=subprocess.STDOUT,
            start_new_session=True,
        )
    deadline = time.monotonic() + _START_SECONDS
    while not _is_listening(control_port):
        if process.poll() is not None or time.monotonic() > deadline:
            process.kill()
            tail = log_path.read_text()[-3000:]
            sys.exit(f"{flow_name} didn't start:\n{tail}\n\nAll of it: {log_path}")
        time.sleep(0.2)


def finish() -> None:
    """Decide whether the flow passed, and exit accordingly."""
    url = _control_url()
    print(_post(f"{url}/command/finish"))
    run_dir = Path(json.loads(CURRENT.read_text())["run_dir"])
    stop()
    print(f"Report: {run_dir / 'report.md'}")
    if not json.loads((run_dir / "result.json").read_text())["passed"]:
        sys.exit(1)


def stop() -> None:
    """End the run without a result."""
    _post(f"{_control_url()}/stop")
    CURRENT.unlink()


def _parse_arguments() -> argparse.Namespace:
    parser = argparse.ArgumentParser(prog="python -m smoke", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    def add(name: str, description: str) -> argparse.ArgumentParser:
        return commands.add_parser(name, help=description, description=description)

    add("list", "List the flows")
    add("start", "Start a flow in a fresh copy of Lykke").add_argument("flow")
    add("look", "Show the time and what is on the page")
    add("advance", "Move time by 10m or 2h, or to a time such as 06:40").add_argument(
        "amount"
    )
    add("open", "Go to a page. This reloads the app").add_argument("path")
    add("use", "Switch to another device. The rest stays open").add_argument(
        "device", choices=list(DEVICES)
    )
    click = add("click", "Click something by its exact name")
    fill = add("fill", "Fill in a field by its exact name")
    swipe = add("swipe", "Swipe the row with this exact text")
    for parser_with_name in (click, fill, swipe):
        parser_with_name.add_argument("name")
        parser_with_name.add_argument("--nth", type=int, help="1 for the first match")
    fill.add_argument("value")
    swipe.add_argument("direction", choices=["left", "right"])
    add("do", "Make something happen outside the app").add_argument("event")
    add("pushes", "List every notification so far")
    add("stop-app", "Stop Lykke but leave its page open")
    add("start-app", "Start Lykke again")
    add("screenshot", "Save a screenshot and print its path").add_argument(
        "name", nargs="?", default="screenshot"
    )
    step = add("step", "Record how a step went")
    step.add_argument("number", type=int)
    step.add_argument("result", choices=["pass", "fail"])
    step.add_argument("note", help="What you saw, such as the text on the page")
    add("finish", "Check what was saved, write the report and stop")
    add("stop", "Stop without a result")
    return parser.parse_args()


def main() -> None:
    arguments = vars(_parse_arguments())
    command = arguments.pop("command")
    if command == "list":
        print("\n".join(list_flows()))
    elif command == "start":
        try:
            start(arguments["flow"])
        except (ValueError, RuntimeError) as error:
            sys.exit(str(error))
    elif command == "finish":
        finish()
    elif command == "stop":
        stop()
    else:
        print(_post(f"{_control_url()}/command/{command}", arguments))


if __name__ == "__main__":
    main()

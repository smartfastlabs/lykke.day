"""The process behind a run: Lykke, its clock, the browser, and a port for commands.

Time stands still between commands. A command takes about a second of it, so that timers
and animations finish, and `advance` goes through every minute with its background work.
"""

import asyncio
import fnmatch
import json
import os
import re
import sys
import traceback
from collections.abc import Awaitable, Callable
from datetime import UTC, datetime, timedelta
from pathlib import Path
from typing import Any

import uvicorn
from fastapi import FastAPI, Request
from fastapi.responses import PlainTextResponse
from freezegun import freeze_time
from loguru import logger
from starlette.exceptions import HTTPException
from starlette.staticfiles import StaticFiles
from starlette.types import Scope

# Before the clock is replaced, so that Pydantic knows the real datetime.
from lykke.app import app as lykke_app
from lykke.presentation.api.routers.dependencies.device import COOKIE_NAME
from lykke.presentation.background import Scheduler

from .browser import DEVICES, Browser
from .flow import Flow, find_event, load_code, load_flow
from .world import World, describe_push

_TICK = timedelta(milliseconds=100)
_MIN_TICKS = 8
_MAX_TICKS = 300
_IDLE_LIMIT_SECONDS = 30 * 60


class _App(StaticFiles):
    """The built app, which decides itself what is at which address."""

    async def get_response(self, path: str, scope: Scope) -> Any:
        try:
            return await super().get_response(path, scope)
        except HTTPException as error:
            if error.status_code != 404 or path.startswith("api/") or "." in path:
                raise
            return await super().get_response("index.html", scope)


class Harness:
    """Runs one flow."""

    def __init__(self, flow: Flow, run_dir: Path, port: int, control_port: int) -> None:
        self.flow = flow
        self.code = load_code(flow)
        self.run_dir = run_dir
        self.port = port
        self.push_url = f"http://127.0.0.1:{control_port}/push"
        self.clock: Any = freeze_time(
            flow.starts_at.astimezone(UTC).replace(tzinfo=None),
            real_asyncio=True,
            # It compares types with the real date, which the fake one isn't.
            ignore=["lykke.core.utils.domain_event_serialization"],
        ).start()
        self.world: World
        # The device that commands are about.
        self.browser: Browser
        self.devices: dict[str, Browser] = {}
        self._token = ""
        self.delivered = 0
        self.steps: dict[int, dict[str, Any]] = {}
        self.app_errors: list[str] = []
        self.done = asyncio.Event()
        self._app_server: uvicorn.Server | None = None
        self._app_task: asyncio.Task[None] | None = None
        self._last_look: datetime
        logger.add(
            lambda message: self.app_errors.append(f"App error: {message}".strip()),
            level="ERROR",
            # Without the traceback, which is in server.log.
            format=lambda _record: "{message}",
        )

    @staticmethod
    def now() -> datetime:
        return datetime.now(UTC)

    @property
    def local_now(self) -> datetime:
        return self.now().astimezone(self.flow.starts_at.tzinfo)

    # Starting

    async def set_up(self) -> None:
        self.world = await World.create(self.flow.starts_at)
        await self.code.seed(self.world)
        self._token = await self.world.finish_setup(self.push_url)
        await self.start_app()
        await self.use("phone")

    async def start_app(self) -> str:
        """Start Lykke. What it kept in memory before is gone."""
        if self._app_task is not None:
            raise ValueError("The app is already running")
        self._app_server = uvicorn.Server(
            uvicorn.Config(
                lykke_app,
                host="127.0.0.1",
                port=self.port,
                log_level="warning",
                timeout_graceful_shutdown=2,
            )
        )
        self._app_task = asyncio.create_task(self._app_server.serve())
        while not self._app_server.started:
            if self._app_task.done():
                raise RuntimeError("Lykke didn't start. See server.log")
            await asyncio.sleep(0.05)
        # The harness is what looks at the time here, so the app's own scheduler is off.
        self._scheduler = Scheduler(lykke_app.state.background)
        self.world.app = lykke_app.state
        self._last_look = self.now()
        await self._scheduler._look(None, self._last_look)
        return "Started"

    async def stop_app(self) -> str:
        """Stop Lykke, as when its machine restarts. The page stays open."""
        if self._app_server is None or self._app_task is None:
            raise ValueError("The app isn't running")
        self._app_server.should_exit = True
        await self._app_task
        self._app_server = self._app_task = self.world.app = None
        return "Stopped"

    # Time

    async def _finish_background_work(self) -> None:
        if self._app_task is None:
            return
        while tasks := list(lykke_app.state.background._tasks):
            await asyncio.wait(tasks)

    async def settle(self) -> None:
        """Let everything that was set in motion come to rest."""
        for tick in range(_MAX_TICKS):
            await asyncio.sleep(_TICK.total_seconds())
            self.clock.tick(_TICK)
            await self._catch_up()
            await self._finish_background_work()
            if tick >= _MIN_TICKS and not any(
                device.loading > 0 for device in self.devices.values()
            ):
                return
        self.browser.errors.append("The page didn't stop loading")

    async def _catch_up(self) -> None:
        for device in self.devices.values():
            await device.catch_up(self.now())

    async def _pass_time(self, until: datetime) -> None:
        minute = timedelta(minutes=1)
        while self.now() < until:
            next_minute = self.now().replace(second=0, microsecond=0) + minute
            self.clock.move_to(min(next_minute, until).replace(tzinfo=None))
            await self._catch_up()
            if next_minute <= until and self._app_task is not None:
                now = self.now()
                await self._scheduler._look(self._last_look, now)
                self._last_look = now
                await self._finish_background_work()
                # Let live updates through before the next minute.
                await asyncio.sleep(0.01)

    # Commands

    async def advance(self, amount: str) -> str:
        """Move time by "10m" or "2h", or to the next time it's "06:40"."""
        if match := re.fullmatch(r"(\d+)([mh])", amount):
            count, unit = int(match[1]), match[2]
            until = self.now() + timedelta(minutes=count * (60 if unit == "h" else 1))
        elif match := re.fullmatch(r"(\d\d):(\d\d)", amount):
            local = self.local_now
            target = local.replace(
                hour=int(match[1]), minute=int(match[2]), second=0, microsecond=0
            )
            if target <= local:
                target += timedelta(days=1)
            until = target.astimezone(UTC)
        else:
            raise ValueError(
                "Give an amount such as 10m or 2h, or a time such as 06:40"
            )
        await self._pass_time(until)
        await self.settle()
        return await self.look()

    async def look(self) -> str:
        return f"{self.local_now:%a %b %d %H:%M:%S}  {await self.browser.look()}"

    async def use(self, device: str) -> str:
        """Switch to a device. The others stay open, as if nobody is looking at them."""
        if device not in self.devices:
            user_settings = DEVICES[device]
            browser = await Browser.launch(
                f"http://127.0.0.1:{self.port}",
                push_url=f"{self.push_url}?device={device}",
                viewport=user_settings.viewport,
                timezone=self.flow.timezone,
                now=self.now(),
            )
            if user_settings.is_signed_in:
                await browser.sign_in(COOKIE_NAME, self._token)
            self.devices[device] = browser
            await browser.open(user_settings.path)
        self.browser = self.devices[device]
        await self.settle()
        return await self.look()

    async def open(self, path: str) -> str:
        await self.browser.open(path)
        await self.settle()
        return await self.look()

    async def click(self, name: str, nth: int | None = None) -> str:
        await self.browser.click(name, nth)
        await self.settle()
        return await self.look()

    async def fill(self, name: str, value: str, nth: int | None = None) -> str:
        await self.browser.fill(name, value, nth)
        await self.settle()
        return await self.look()

    async def swipe(self, name: str, direction: str, nth: int | None = None) -> str:
        await self.browser.swipe(name, direction, nth)
        await self.settle()
        return await self.look()

    async def do(self, event: str) -> str:
        await find_event(self.code, event)(self.world)
        await self.settle()
        return f"Did {event}"

    async def pushes(self) -> str:
        pushes = await self.world.pushes()
        lines = [
            f"{self.world.local_time(push.sent_at)}  {describe_push(push)}"
            for push in pushes
        ]
        return "\n".join(lines) or "No notifications yet"

    async def screenshot(self, name: str = "screenshot") -> str:
        path = self.run_dir / f"{Path(name).stem}.png"
        await self.browser.screenshot(path)
        return str(path)

    async def step(self, number: int, result: str, note: str) -> str:
        """Record how a step went. Recording it again replaces the first result."""
        if number not in self.flow.steps:
            raise ValueError(f"There is no step {number}")
        if number > 1 and number - 1 not in self.steps:
            raise ValueError(f"Record step {number - 1} first, right after doing it")
        if not note.strip():
            raise ValueError("Say what you saw")
        await self.screenshot(f"step-{number}")
        self.steps[number] = {
            "result": result,
            "note": note,
            "time": f"{self.local_now:%H:%M:%S}",
        }
        left = [step for step in self.flow.steps if step not in self.steps]
        return f"Step {number}: {result}. Left: {left or 'none, so run finish'}"

    async def finish(self) -> str:
        """Check what was saved, and decide. Only this decides whether a flow passed."""
        problems = [
            f"Step {number} failed: {step['note']}"
            for number, step in sorted(self.steps.items())
            if step["result"] == "fail"
        ]
        problems += [
            f"Step {number} wasn't recorded"
            for number in self.flow.steps
            if number not in self.steps
        ]
        checked = "passed"
        try:
            await self.code.check(self.world)
        except Exception as error:  # pylint: disable=broad-except
            line = traceback.extract_tb(error.__traceback__)[-1].line
            checked = "failed"
            problems.append(f"check(): {error or type(error).__name__} [{line}]")
        # Each one can go to several devices.
        sent = sum(
            len(push.push_subscription_ids)
            for push in await self.world.pushes()
            if push.status == "success"
        )
        if sent != self.delivered:
            problems.append(
                f"{sent} notifications were saved as sent, {self.delivered} arrived"
            )
        # The same thing often goes wrong every minute.
        refused: tuple[str, ...] = getattr(self.code, "REFUSED", ())
        happened = {error for browser in self.devices.values() for error in browser.errors}
        problems += [
            f"This should be refused: {request}"
            for request in refused
            if not fnmatch.filter(happened, request)
        ]
        errors = [
            f"On the {name}: {error}"
            for name, device in self.devices.items()
            for error in device.errors
            if not any(fnmatch.fnmatch(error, request) for request in refused)
        ]
        problems += dict.fromkeys(errors + self.app_errors)
        return self._report(problems, checked)

    def _report(self, problems: list[str], checked: str) -> str:
        passed = not problems
        result = {"flow": self.flow.name, "passed": passed, "problems": problems}
        (self.run_dir / "result.json").write_text(json.dumps(result, indent=2))
        lines = [f"# {self.flow.name}: {'passed' if passed else 'FAILED'}", ""]
        lines += [f"- {problem}" for problem in problems] + [""] * bool(problems)
        lines += [f"Checks of what was saved: {checked}", ""]
        lines += ["| Step | Time | Result | Note |", "|---|---|---|---|"]
        lines += [
            f"| [{number}](step-{number}.png) | {step['time']} | {step['result']} "
            f"| {step['note'].replace('|', '/')} |"
            for number, step in sorted(self.steps.items())
        ]
        report = "\n".join(lines) + "\n"
        (self.run_dir / "report.md").write_text(report)
        return report

    async def shut_down(self) -> None:
        if self._app_task is not None:
            await self.stop_app()
        self.done.set()


def _build_control(harness: Harness, touch: Callable[[], None]) -> FastAPI:
    """The port that `python -m smoke` and pushes go to."""
    control = FastAPI(openapi_url=None)
    turn = asyncio.Lock()
    commands: dict[str, Callable[..., Awaitable[str]]] = {
        "advance": harness.advance,
        "click": harness.click,
        "do": harness.do,
        "fill": harness.fill,
        "finish": harness.finish,
        "look": harness.look,
        "open": harness.open,
        "pushes": harness.pushes,
        "screenshot": harness.screenshot,
        "start-app": harness.start_app,
        "step": harness.step,
        "stop-app": harness.stop_app,
        "swipe": harness.swipe,
        "use": harness.use,
    }

    @control.post("/push", status_code=201)
    async def push() -> None:
        harness.delivered += 1

    @control.post("/command/{name}")
    async def command(name: str, request: Request) -> PlainTextResponse:
        touch()
        async with turn:
            try:
                return PlainTextResponse(await commands[name](**await request.json()))
            except ValueError as error:
                return PlainTextResponse(str(error), status_code=400)
            except Exception:  # pylint: disable=broad-except
                return PlainTextResponse(traceback.format_exc(), status_code=500)
            finally:
                touch()

    @control.post("/stop")
    async def stop() -> None:
        await harness.shut_down()

    return control


async def main(flow_name: str, run_dir: Path, port: int, control_port: int) -> None:
    """Set a flow up, and take commands until told to stop."""
    lykke_app.mount("/", _App(directory=os.environ["SMOKE_FRONTEND"], html=True))
    harness = Harness(load_flow(flow_name), run_dir, port, control_port)
    loop = asyncio.get_running_loop()
    last_used = loop.time()

    def touch() -> None:
        nonlocal last_used
        last_used = loop.time()

    await harness.set_up()
    control = uvicorn.Server(
        uvicorn.Config(
            _build_control(harness, touch),
            host="127.0.0.1",
            port=control_port,
            log_level="warning",
        )
    )
    control_task = asyncio.create_task(control.serve())
    # Don't stay around if whoever started this never came back.
    while loop.time() - last_used < _IDLE_LIMIT_SECONDS:
        try:
            await asyncio.wait_for(harness.done.wait(), 10)
            break
        except TimeoutError:
            continue
    control.should_exit = True
    await control_task
    # The browser and its driver go down with this process.
    os._exit(0)


if __name__ == "__main__":
    asyncio.run(
        main(sys.argv[1], Path(sys.argv[2]), int(sys.argv[3]), int(sys.argv[4]))
    )

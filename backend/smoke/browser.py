"""The browser a flow is done in, with its clock set by the harness."""

import json
from dataclasses import dataclass
from datetime import datetime, timedelta
from pathlib import Path
from urllib.parse import urlsplit

from playwright.async_api import (
    BrowserContext,
    Error,
    Locator,
    Page,
    Request,
    Response,
    async_playwright,
)

_CLICK_TIMEOUT = 3000
# Their parts depend on the locale when typed, so these are set in one go.
_PICKED_TYPES = {"date", "time"}
# Snapshots leave out what those are set to.
_PICKED_VALUES = """
() => [...document.querySelectorAll("input[type=date], input[type=time]")]
    .filter((field) => field.checkVisibility())
    .map((field) => {
        const name = field.labels[0]?.textContent.trim() || field.ariaLabel
            || field.placeholder;
        return `- "${name}" is set to "${field.value}"`;
    })
"""
_SWIPE_DISTANCE = 150


@dataclass(frozen=True)
class Device:
    """Something the owner opens Lykke on."""

    viewport: tuple[int, int]
    path: str
    is_signed_in: bool = True


# Browsers subscribe to notifications with their maker's servers. This stands in for them,
# and is as strict about the key.
_PUSH_SERVICE = """(endpoint) => {
  // Not in frames of other sites.
  if (!navigator.serviceWorker) return;
  const decode = (text) =>
    Uint8Array.from(atob(text.replace(/-/g, "+").replace(/_/g, "/")), (c) => c.charCodeAt(0));
  const curve = { name: "ECDH", namedCurve: "P-256" };
  const subscribe = async ({ applicationServerKey }) => {
    await crypto.subtle.importKey("raw", decode(applicationServerKey), curve, true, []);
    const { publicKey } = await crypto.subtle.generateKey(curve, true, ["deriveBits"]);
    const keys = {
      p256dh: await crypto.subtle.exportKey("raw", publicKey),
      auth: crypto.getRandomValues(new Uint8Array(16)).buffer,
    };
    return { endpoint, getKey: (name) => keys[name] };
  };
  const pushManager = { subscribe, getSubscription: async () => null };
  Object.defineProperty(navigator.serviceWorker, "ready", {
    value: Promise.resolve({ pushManager }),
  });
}"""

DEVICES = {
    "phone": Device((390, 844), "/me/today"),
    "kiosk": Device((1280, 800), "/me/today/kiosk"),
    # Never had Lykke open before.
    "laptop": Device((1280, 800), "/", is_signed_in=False),
}


class Browser:
    """The browser on one device."""

    def __init__(self, url: str, context: BrowserContext, page: Page) -> None:
        self._url = url
        self._context = context
        self.page = page
        self.loading = 0
        self.errors: list[str] = []

    @classmethod
    async def launch(
        cls,
        url: str,
        *,
        push_url: str,
        viewport: tuple[int, int],
        timezone: str,
        now: datetime,
    ) -> Browser:
        playwright = await async_playwright().start()
        browser = await playwright.chromium.launch(channel="chromium")
        width, height = viewport
        context = await browser.new_context(
            viewport={"width": width, "height": height},
            timezone_id=timezone,
            locale="en-US",
            # A page from an earlier build would make every result meaningless.
            service_workers="block",
        )
        # Pausing needs to go forward, if only a little.
        await context.clock.install(time=now - timedelta(seconds=1))
        await context.clock.pause_at(now)
        await context.grant_permissions(["notifications"])
        await context.add_init_script(f"({_PUSH_SERVICE})({json.dumps(push_url)})")
        page = await context.new_page()
        self = cls(url, context, page)
        # Nothing here should depend on the internet.
        await context.route(
            lambda target: urlsplit(target).netloc != urlsplit(url).netloc,
            lambda route: route.abort(),
        )
        page.on("pageerror", lambda error: self.errors.append(f"Page error: {error}"))
        page.on("request", self._on_request)
        page.on("requestfinished", self._on_request_done)
        page.on("requestfailed", self._on_request_done)
        page.on("response", self._on_response)
        return self

    def _on_request(self, _request: Request) -> None:
        self.loading += 1

    def _on_request_done(self, _request: Request) -> None:
        self.loading -= 1

    def _on_response(self, response: Response) -> None:
        if response.status >= 400:
            self.errors.append(
                f"{response.request.method} {urlsplit(response.url).path} "
                f"answered {response.status}"
            )

    async def sign_in(self, cookie: str, token: str) -> None:
        await self._context.add_cookies(
            [{"name": cookie, "value": token, "url": self._url, "httpOnly": True}]
        )

    async def catch_up(self, now: datetime) -> None:
        """Move the page's clock to now. Timers that are due fire once."""
        behind = now.timestamp() * 1000 - await self.page.evaluate("Date.now()")
        if behind >= 1:
            await self._context.clock.fast_forward(int(behind))

    async def open(self, path: str) -> None:
        await self.page.goto(self._url + path)

    async def look(self) -> str:
        """Describe the page the way a screen reader would."""
        path = urlsplit(self.page.url).path
        snapshot = await self.page.locator("body").aria_snapshot()
        lines = [line for line in snapshot.splitlines() if line.strip() != "- img"]
        return "\n".join([path, *lines, *await self.page.evaluate(_PICKED_VALUES)])

    async def screenshot(self, path: Path) -> None:
        await self.page.screenshot(path=path)

    async def _find(self, name: str, nth: int | None, *, any_text: bool) -> Locator:
        page = self.page
        text = page.get_by_text(name, exact=True)
        options = (
            [text]
            if any_text
            else [
                page.get_by_role("button", name=name, exact=True),
                page.get_by_role("link", name=name, exact=True),
                page.get_by_label(name, exact=True),
                page.get_by_placeholder(name, exact=True),
                text,
            ]
        )
        for option in options:
            visible = option.filter(visible=True)
            count = await visible.count()
            if count == 0:
                continue
            if nth is None and count > 1:
                raise ValueError(
                    f"{count} things are called {name!r}. Add --nth 1 to {count}"
                )
            return visible.nth((nth or 1) - 1)
        raise ValueError(f"Nothing visible is called exactly {name!r}. Try `look`")

    async def click(self, name: str, nth: int | None = None) -> None:
        target = await self._find(name, nth, any_text=False)
        try:
            await target.click(timeout=_CLICK_TIMEOUT)
        except Error as error:
            raise ValueError(f"Couldn't click {name!r}: {error.message}") from error

    async def fill(self, name: str, value: str, nth: int | None = None) -> None:
        """Replace what a field says, the way a person would."""
        target = await self._find(name, nth, any_text=False)
        kind = await target.evaluate("field => field.type")
        if kind == "select-one":
            await target.select_option(label=value, timeout=_CLICK_TIMEOUT)
            return
        if kind in _PICKED_TYPES:
            await target.fill(value, timeout=_CLICK_TIMEOUT)
            return
        # Typing goes to whatever has the focus, so this notices when a field loses it.
        await target.fill("", timeout=_CLICK_TIMEOUT)
        await target.focus()
        await self.page.keyboard.type(value)

    async def swipe(self, name: str, direction: str, nth: int | None = None) -> None:
        """Drag something sideways, starting from the middle of its text."""
        distance = {"left": -_SWIPE_DISTANCE, "right": _SWIPE_DISTANCE}[direction]
        target = await self._find(name, nth, any_text=True)
        await target.scroll_into_view_if_needed()
        box = await target.bounding_box()
        assert box is not None
        # Start where there is room to go, on screens narrower than two swipes.
        assert self.page.viewport_size is not None
        middle = self.page.viewport_size["width"] / 2
        x, y = middle - distance / 2, box["y"] + box["height"] / 2
        await self.page.mouse.move(x, y)
        await self.page.mouse.down()
        await self.page.mouse.move(x + distance, y, steps=10)
        await self.page.mouse.up()

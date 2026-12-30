"""Signing in and out, and what a signed-out visitor can reach."""

import re
from uuid import uuid4

import pytest
from fastapi.routing import APIRoute, APIWebSocketRoute
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from lykke.app import app
from lykke.application.commands.auth import (
    RemoveAllDevicesCommand,
    RemoveAllDevicesHandler,
    RemoveDeviceCommand,
    RemoveDeviceHandler,
)
from lykke.application.queries.auth import ListDevicesHandler, ListDevicesQuery
from lykke.core.config import app_config
from lykke.presentation.api.routers import auth as auth_router
from lykke.presentation.api.routers.dependencies import device as device_dependency
from lykke.presentation.api.routers.dependencies.device import COOKIE_NAME

# Everything reachable without signing in.
PUBLIC_ROUTES = {
    ("POST", "/auth/login"),
    ("GET", "/health"),
}

SOCKETS = [r.path for r in app.routes if isinstance(r, APIWebSocketRoute)]


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch):
    monkeypatch.setattr(auth_router.FailedLoginDelay, "MAX_SECONDS", 0.0)
    monkeypatch.setattr(device_dependency, "_SESSION_CHECK_SECONDS", 0.05)


async def _list_devices(handlers):
    return await handlers.query_factory.create(ListDevicesHandler).handle(
        ListDevicesQuery()
    )


def _path(template: str) -> str:
    return re.sub(r"\{[^}]+\}", str(uuid4()), template)


def test_every_route_rejects_signed_out_requests(test_client: TestClient):
    checked = 0
    for route in app.routes:
        if not isinstance(route, APIRoute):
            continue
        for method in route.methods:
            if (method, route.path) in PUBLIC_ROUTES:
                continue
            response = test_client.request(method, _path(route.path))
            assert response.status_code == 401, f"{method} {route.path}"
            checked += 1
    assert checked > 50


def test_public_routes_are_exactly_the_expected_ones():
    everything = {
        (method, route.path)
        for route in app.routes
        if isinstance(route, APIRoute)
        for method in route.methods
    }
    assert everything >= PUBLIC_ROUTES
    # There are no accounts, and Lykke is only set up on the machine itself.
    for _, path in everything:
        assert not re.search("register|password|setup|sign-?up|early-access", path)


@pytest.mark.parametrize("path", SOCKETS)
def test_sockets_reject_signed_out_and_unknown_devices(test_client: TestClient, path):
    for token in (None, "not-a-real-token"):
        if token:
            test_client.cookies.set(COOKIE_NAME, token)
        with (
            pytest.raises(WebSocketDisconnect) as closed,
            test_client.websocket_connect(path),
        ):
            pass
        assert closed.value.code == device_dependency.WS_SIGNED_OUT


@pytest.mark.asyncio
@pytest.mark.parametrize("path", SOCKETS)
async def test_sockets_reject_other_websites(authenticated_client, path):
    client = await authenticated_client()

    with (
        pytest.raises(WebSocketDisconnect) as closed,
        client.websocket_connect(path, headers={"origin": "https://evil.example"}),
    ):
        pass
    assert closed.value.code == device_dependency.WS_WRONG_ORIGIN

    with client.websocket_connect(path, headers={"origin": "http://testserver"}):
        pass


@pytest.mark.asyncio
async def test_login_and_logout(test_client: TestClient, set_up, get_handlers):
    code = await set_up()

    response = test_client.post("/auth/login", json={"code": "wrong"})
    assert response.status_code == 401
    assert COOKIE_NAME not in test_client.cookies

    iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0) Version/19.0 Safari/604.1"
    response = test_client.post(
        "/auth/login", json={"code": code}, headers={"user-agent": iphone}
    )
    assert response.status_code == 204
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert test_client.get("/settings").json()["name"] == "Sam"
    assert (await _list_devices(await get_handlers()))[0].name == "iPhone, Safari"

    token = test_client.cookies[COOKIE_NAME]
    assert test_client.post("/auth/logout").status_code == 204
    test_client.cookies.set(COOKIE_NAME, token)
    assert test_client.get("/settings").status_code == 401


@pytest.mark.asyncio
async def test_code_ignores_case_and_dashes(test_client, set_up):
    code = await set_up()

    response = test_client.post(
        "/auth/login", json={"code": code.replace("-", " ").upper()}
    )

    assert response.status_code == 204


@pytest.mark.asyncio
@pytest.mark.parametrize("path", SOCKETS)
async def test_signing_all_out_reaches_every_device_and_open_socket(
    test_client: TestClient, set_up, get_handlers, path
):
    test_client.post("/auth/login", json={"code": await set_up()})
    handlers = await get_handlers()

    with test_client.websocket_connect(path) as socket:
        await handlers.create(RemoveAllDevicesHandler).handle(RemoveAllDevicesCommand())
        with pytest.raises(WebSocketDisconnect) as closed:
            while True:
                socket.receive_json()
    assert closed.value.code == device_dependency.WS_SIGNED_OUT

    assert test_client.get("/settings").status_code == 401


@pytest.mark.asyncio
async def test_one_device_adds_another_and_signs_it_out(
    test_client: TestClient, set_up
):
    test_client.post("/auth/login", json={"code": await set_up()})
    first = test_client.cookies[COOKIE_NAME]

    created = test_client.post("/auth/login-codes")
    assert created.status_code == 201
    test_client.cookies.clear()
    test_client.post("/auth/login", json={"code": created.json()["code"]})
    second = test_client.cookies[COOKIE_NAME]
    assert second != first

    devices = test_client.get("/auth/devices").json()
    assert sorted(device["is_current"] for device in devices) == [False, True]
    assert set(devices[0]) == {"id", "name", "created_at", "last_seen_at", "is_current"}

    [other] = [device for device in devices if not device["is_current"]]
    assert test_client.delete(f"/auth/devices/{other['id']}").status_code == 204
    assert test_client.delete(f"/auth/devices/{other['id']}").status_code == 404
    assert test_client.get("/settings").status_code == 200
    test_client.cookies.clear()
    test_client.cookies.set(COOKIE_NAME, first)
    assert test_client.get("/settings").status_code == 401


@pytest.mark.asyncio
async def test_devices_can_be_renamed(test_client: TestClient, set_up):
    test_client.post("/auth/login", json={"code": await set_up()})
    [device] = test_client.get("/auth/devices").json()
    url = f"/auth/devices/{device['id']}"

    renamed = test_client.patch(url, json={"name": " Kitchen tablet "})
    assert renamed.json() == {**device, "name": "Kitchen tablet"}
    assert test_client.get("/auth/devices").json() == [renamed.json()]

    for name in ("", "  ", "x" * 101, None):
        assert test_client.patch(url, json={"name": name}).status_code == 422
    unknown = test_client.patch(f"/auth/devices/{uuid4()}", json={"name": "Mac"})
    assert unknown.status_code == 404


@pytest.mark.asyncio
@pytest.mark.parametrize(
    ("address", "has_qr_code"),
    [("https://lykke.example", True), ("http://localhost:8888", False)],
)
async def test_only_offers_a_qr_code_that_other_devices_can_open(
    authenticated_client, monkeypatch, address, has_qr_code
):
    client = await authenticated_client()
    monkeypatch.setitem(vars(app_config), "WEB_DOMAIN", address)

    qr_code = client.post("/auth/login-codes").json()["qr_code"]

    assert (qr_code or "").startswith("data:image/svg+xml") is has_qr_code


def test_wrong_guesses_wait_longer_and_longer(monkeypatch):
    monkeypatch.setattr(auth_router.FailedLoginDelay, "MAX_SECONDS", 8.0)
    delay = auth_router.FailedLoginDelay()

    delays = [delay.next_delay() for _ in range(20)]

    assert delays[:4] == [0.25, 0.5, 1.0, 2.0]
    assert delays[-1] == 8.0


def test_google_cannot_be_connected_over_the_api():
    paths = [getattr(route, "path", "") for route in app.routes]

    assert "/calendars/sync" in paths
    assert not [path for path in paths if "google" in path]

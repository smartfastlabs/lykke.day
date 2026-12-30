"""Signing in and out, and what a signed-out visitor can reach."""

import re
from uuid import uuid4

import pytest
from fastapi.routing import APIRoute, APIWebSocketRoute
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

from lykke.app import app
from lykke.application.commands.auth import (
    RemoveDeviceCommand,
    RemoveDeviceHandler,
    ResetPasswordCommand,
    ResetPasswordHandler,
)
from lykke.application.queries.auth import ListDevicesHandler, ListDevicesQuery
from lykke.presentation.api.routers import auth as auth_router
from lykke.presentation.api.routers.dependencies import user as user_dependency
from lykke.presentation.api.routers.dependencies.user import COOKIE_NAME

# Everything reachable without signing in.
PUBLIC_ROUTES = {
    ("POST", "/auth/login"),
    ("GET", "/health"),
}

SOCKETS = [r.path for r in app.routes if isinstance(r, APIWebSocketRoute)]


@pytest.fixture(autouse=True)
def _no_waiting(monkeypatch):
    monkeypatch.setattr(auth_router.FailedLoginDelay, "MAX_SECONDS", 0.0)
    monkeypatch.setattr(user_dependency, "_SESSION_CHECK_SECONDS", 0.05)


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
    # Accounts and passwords are managed on the machine, never over the API.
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
        assert closed.value.code == user_dependency.WS_SIGNED_OUT


@pytest.mark.asyncio
@pytest.mark.parametrize("path", SOCKETS)
async def test_sockets_reject_other_websites(authenticated_client, path):
    client, _ = await authenticated_client()

    with (
        pytest.raises(WebSocketDisconnect) as closed,
        client.websocket_connect(path, headers={"origin": "https://evil.example"}),
    ):
        pass
    assert closed.value.code == user_dependency.WS_WRONG_ORIGIN

    with client.websocket_connect(path, headers={"origin": "http://testserver"}):
        pass


@pytest.mark.asyncio
async def test_login_and_logout(
    test_client: TestClient, owner_password, owner_handlers
):
    password = await owner_password()

    response = test_client.post("/auth/login", json={"password": "wrong"})
    assert response.status_code == 401
    assert COOKIE_NAME not in test_client.cookies

    iphone = "Mozilla/5.0 (iPhone; CPU iPhone OS 19_0) Version/19.0 Safari/604.1"
    response = test_client.post(
        "/auth/login", json={"password": password}, headers={"user-agent": iphone}
    )
    assert response.status_code == 204
    cookie = response.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=lax" in cookie
    assert test_client.get("/me").json()["name"] == "Owner"
    assert (await _list_devices(await owner_handlers()))[0].name == "iPhone, Safari"

    token = test_client.cookies[COOKIE_NAME]
    assert test_client.post("/auth/logout").status_code == 204
    test_client.cookies.set(COOKIE_NAME, token)
    assert test_client.get("/me").status_code == 401


@pytest.mark.asyncio
async def test_password_ignores_case_and_dashes(test_client, owner_password):
    password = await owner_password()

    response = test_client.post(
        "/auth/login", json={"password": password.replace("-", " ").upper()}
    )

    assert response.status_code == 204


@pytest.mark.asyncio
@pytest.mark.parametrize("path", SOCKETS)
async def test_reset_signs_out_every_device_and_open_socket(
    test_client: TestClient, owner_password, owner_handlers, path
):
    old_password = await owner_password()
    test_client.post("/auth/login", json={"password": old_password})

    handlers = await owner_handlers()

    with test_client.websocket_connect(path) as socket:
        new_password = await handlers.create(ResetPasswordHandler).handle(
            ResetPasswordCommand()
        )
        with pytest.raises(WebSocketDisconnect) as closed:
            while True:
                socket.receive_json()
    assert closed.value.code == user_dependency.WS_SIGNED_OUT

    assert test_client.get("/me").status_code == 401
    login = {"password": old_password}
    assert test_client.post("/auth/login", json=login).status_code == 401
    login = {"password": new_password}
    assert test_client.post("/auth/login", json=login).status_code == 204


@pytest.mark.asyncio
async def test_removing_one_device_leaves_the_others(
    test_client, owner_password, owner_handlers
):
    password = await owner_password()
    test_client.post("/auth/login", json={"password": password})
    first = test_client.cookies[COOKIE_NAME]
    handlers = await owner_handlers()
    [first_device] = await _list_devices(handlers)
    test_client.cookies.clear()
    test_client.post("/auth/login", json={"password": password})

    await handlers.create(RemoveDeviceHandler).handle(
        RemoveDeviceCommand(device_session_id=first_device.id)
    )

    assert test_client.get("/me").status_code == 200
    test_client.cookies.clear()
    test_client.cookies.set(COOKIE_NAME, first)
    assert test_client.get("/me").status_code == 401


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

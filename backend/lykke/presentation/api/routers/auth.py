"""Sign in and out, and see and change which devices are signed in."""

import asyncio
import re
import time
from typing import Annotated
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from loguru import logger

from lykke.application.commands.auth import (
    CreateLoginCodeCommand,
    CreateLoginCodeHandler,
    LogInCommand,
    LogInHandler,
    RemoveDeviceCommand,
    RemoveDeviceHandler,
    RenameDeviceCommand,
    RenameDeviceHandler,
)
from lykke.application.queries.auth import ListDevicesHandler, ListDevicesQuery
from lykke.core.config import app_config
from lykke.core.exceptions import AuthenticationError
from lykke.domain.entities import DeviceSessionEntity
from lykke.presentation.api.schemas import (
    DeviceSessionSchema,
    DeviceSessionUpdateSchema,
    LoginCodeSchema,
    LoginSchema,
)
from lykke.presentation.api.schemas.mappers import map_device_session_to_schema
from lykke.presentation.login_link import get_login_link, make_qr_code

from .dependencies.device import COOKIE_NAME, authenticate_device
from .dependencies.factories import create_command_handler, create_query_handler

public_router = APIRouter()
router = APIRouter()

_COOKIE_MAX_AGE_SECONDS = 400 * 24 * 3600  # the longest browsers allow


class FailedLoginDelay:
    """Slow down repeated wrong guesses, without ever locking the owner out.

    Only wrong codes wait, so somebody guessing can't hold up a correct login.
    """

    MAX_SECONDS = 8.0
    FORGET_AFTER_SECONDS = 15 * 60

    def __init__(self) -> None:
        self._failures = 0
        self._last_failure = 0.0

    def next_delay(self) -> float:
        now = time.monotonic()
        if now - self._last_failure > self.FORGET_AFTER_SECONDS:
            self._failures = 0
        self._last_failure = now
        self._failures = min(self._failures + 1, 10)
        return float(min(0.25 * 2 ** (self._failures - 1), self.MAX_SECONDS))


_failed_login_delay = FailedLoginDelay()

_SYSTEMS = (
    ("iPhone", "iPhone"),
    ("iPad", "iPad"),
    ("Android", "Android"),
    ("Macintosh", "Mac"),
    ("Windows", "Windows"),
    ("Linux", "Linux"),
)
_BROWSERS = (
    ("Edg", "Edge"),
    ("Firefox|FxiOS", "Firefox"),
    ("Chrome|CriOS", "Chrome"),
    ("Safari", "Safari"),
)


def describe_device(user_agent: str) -> str:
    """Turn a User-Agent into something recognisable, like "iPhone, Safari"."""
    system = next((name for key, name in _SYSTEMS if key in user_agent), None)
    browser = next((n for pattern, n in _BROWSERS if re.search(pattern, user_agent)), None)
    return ", ".join(part for part in (system, browser) if part) or "Unknown device"


def _cookie_is_secure() -> bool:
    return urlsplit(app_config.WEB_DOMAIN).scheme == "https"


@public_router.post("/login", status_code=204)
async def login(
    data: LoginSchema,
    request: Request,
    response: Response,
    handler: Annotated[LogInHandler, Depends(create_command_handler(LogInHandler))],
) -> None:
    """Sign this device in with a one-time code."""
    try:
        token = await handler.handle(
            LogInCommand(
                code=data.code,
                device_name=describe_device(request.headers.get("user-agent", "")),
            )
        )
    except AuthenticationError as error:
        logger.warning("Failed login attempt")
        await asyncio.sleep(_failed_login_delay.next_delay())
        raise HTTPException(status_code=401, detail=error.message) from error

    response.set_cookie(
        COOKIE_NAME,
        token,
        max_age=_COOKIE_MAX_AGE_SECONDS,
        httponly=True,
        secure=_cookie_is_secure(),
        samesite="lax",
    )


@router.post("/logout", status_code=204)
async def logout(
    response: Response,
    device: Annotated[DeviceSessionEntity, Depends(authenticate_device)],
    handler: Annotated[
        RemoveDeviceHandler, Depends(create_command_handler(RemoveDeviceHandler))
    ],
) -> None:
    """Sign this device out."""
    await handler.handle(RemoveDeviceCommand(device_session_id=device.id))
    response.delete_cookie(
        COOKIE_NAME, httponly=True, secure=_cookie_is_secure(), samesite="lax"
    )


@router.post("/login-codes", response_model=LoginCodeSchema, status_code=201)
async def create_login_code(
    handler: Annotated[
        CreateLoginCodeHandler, Depends(create_command_handler(CreateLoginCodeHandler))
    ],
) -> LoginCodeSchema:
    """Get a code for signing in on another device. An earlier code stops working."""
    created = await handler.handle(CreateLoginCodeCommand())
    link = get_login_link(created.code)
    return LoginCodeSchema(
        code=created.code,
        expires_at=created.expires_at,
        qr_code=make_qr_code(link).svg_data_uri(scale=8, light="white") if link else None,
    )


@router.get("/devices", response_model=list[DeviceSessionSchema])
async def list_devices(
    current: Annotated[DeviceSessionEntity, Depends(authenticate_device)],
    handler: Annotated[
        ListDevicesHandler, Depends(create_query_handler(ListDevicesHandler))
    ],
) -> list[DeviceSessionSchema]:
    """List every signed-in device, most recently used first."""
    devices = await handler.handle(ListDevicesQuery())
    return [
        map_device_session_to_schema(device, is_current=device.id == current.id)
        for device in devices
    ]


@router.patch("/devices/{device_id}", response_model=DeviceSessionSchema)
async def rename_device(
    device_id: UUID,
    update_data: DeviceSessionUpdateSchema,
    current: Annotated[DeviceSessionEntity, Depends(authenticate_device)],
    handler: Annotated[
        RenameDeviceHandler, Depends(create_command_handler(RenameDeviceHandler))
    ],
) -> DeviceSessionSchema:
    """Change what a device is called, also the one that asks."""
    renamed = await handler.handle(
        RenameDeviceCommand(device_session_id=device_id, name=update_data.name)
    )
    return map_device_session_to_schema(renamed, is_current=renamed.id == current.id)


@router.delete("/devices/{device_id}", status_code=204)
async def remove_device(
    device_id: UUID,
    handler: Annotated[
        RemoveDeviceHandler, Depends(create_command_handler(RemoveDeviceHandler))
    ],
) -> None:
    """Sign another device out."""
    await handler.handle(RemoveDeviceCommand(device_session_id=device_id))

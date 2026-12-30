"""Sign in and out. Everything else about accounts happens on the machine itself."""

import asyncio
import re
import time
from typing import Annotated
from urllib.parse import urlsplit

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from loguru import logger

from lykke.application.commands.auth import (
    AuthenticatedDevice,
    LogInCommand,
    LogInHandler,
    RemoveDeviceCommand,
    RemoveDeviceHandler,
)
from lykke.application.unit_of_work import UnitOfWorkFactory
from lykke.core.config import settings
from lykke.core.exceptions import AuthenticationError
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from lykke.presentation.api.schemas.auth import LoginSchema

from .dependencies.factories import create_command_handler
from .dependencies.services import get_unit_of_work_factory
from .dependencies.user import COOKIE_NAME, authenticate_device

public_router = APIRouter()
router = APIRouter()

_COOKIE_MAX_AGE_SECONDS = 400 * 24 * 3600  # the longest browsers allow


class FailedLoginDelay:
    """Slow down repeated wrong guesses, without ever locking the owner out.

    Only wrong passwords wait, so somebody guessing can't hold up a correct login.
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
    return urlsplit(settings.WEB_DOMAIN).scheme == "https"


def get_log_in_handler(
    uow_factory: Annotated[UnitOfWorkFactory, Depends(get_unit_of_work_factory)],
) -> LogInHandler:
    """Get the login handler. Nobody is signed in yet, so it isn't user-scoped."""
    return LogInHandler(
        identity_access=UnauthenticatedIdentityAccess(), uow_factory=uow_factory
    )


@public_router.post("/login", status_code=204)
async def login(
    data: LoginSchema,
    request: Request,
    response: Response,
    handler: Annotated[LogInHandler, Depends(get_log_in_handler)],
) -> None:
    """Sign this device in with the owner's password."""
    try:
        token = await handler.handle(
            LogInCommand(
                password=data.password,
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
    device: Annotated[AuthenticatedDevice, Depends(authenticate_device)],
    handler: Annotated[
        RemoveDeviceHandler, Depends(create_command_handler(RemoveDeviceHandler))
    ],
) -> None:
    """Sign this device out."""
    await handler.handle(RemoveDeviceCommand(device_session_id=device.session_id))
    response.delete_cookie(
        COOKIE_NAME, httponly=True, secure=_cookie_is_secure(), samesite="lax"
    )

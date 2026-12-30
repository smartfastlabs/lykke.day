"""Who is making this request.

`authenticate_device` guards the whole API router, so every route is private unless it
is mounted on the public router on purpose. It works for HTTP and WebSocket routes.
"""

import asyncio
from typing import Annotated
from urllib.parse import urlsplit
from uuid import UUID

from fastapi import Depends, HTTPException, WebSocket, WebSocketException
from starlette.requests import HTTPConnection

from lykke.application.commands.auth import (
    AuthenticatedDevice,
    AuthenticateDeviceCommand,
    AuthenticateDeviceHandler,
)
from lykke.application.queries.auth import GetDeviceHandler, GetDeviceQuery
from lykke.core.config import settings
from lykke.core.exceptions import AuthenticationError, NotFoundError
from lykke.domain.entities import UserEntity
from lykke.infrastructure.gateways import InMemoryPubSubGateway
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory

COOKIE_NAME = "lykke_auth"
WS_SIGNED_OUT = 4401
WS_WRONG_ORIGIN = 4403
_SESSION_CHECK_SECONDS = 5.0


def _is_same_origin(connection: HTTPConnection) -> bool:
    """Browsers don't apply CORS to WebSockets, so check where the page came from.

    Clients that aren't browsers send no Origin, and have no cookies to steal.
    """
    origin = connection.headers.get("origin")
    if origin is None:
        return True
    allowed_hosts = {
        connection.headers.get("host"),
        urlsplit(settings.WEB_DOMAIN).netloc,
    }
    return urlsplit(origin).netloc in allowed_hosts


def get_authenticate_device_handler() -> AuthenticateDeviceHandler:
    """Get the handler that decides who is signed in, for HTTP and WebSocket routes."""
    return AuthenticateDeviceHandler(
        identity_access=UnauthenticatedIdentityAccess(),
        # It only records when a device was last used, which apps don't hear about.
        uow_factory=SqlAlchemyUnitOfWorkFactory(pubsub_gateway=InMemoryPubSubGateway()),
    )


async def authenticate_device(
    connection: HTTPConnection,
    handler: Annotated[
        AuthenticateDeviceHandler, Depends(get_authenticate_device_handler)
    ],
) -> AuthenticatedDevice:
    """Resolve the signed-in device, or reject the request."""
    is_websocket = connection.scope["type"] == "websocket"
    if is_websocket and not _is_same_origin(connection):
        raise WebSocketException(code=WS_WRONG_ORIGIN, reason="Wrong origin")

    try:
        return await handler.handle(
            AuthenticateDeviceCommand(token=connection.cookies.get(COOKIE_NAME, ""))
        )
    except AuthenticationError as error:
        if is_websocket:
            raise WebSocketException(code=WS_SIGNED_OUT, reason="Signed out") from error
        raise HTTPException(status_code=401, detail=error.message) from error


async def get_current_user(
    device: Annotated[AuthenticatedDevice, Depends(authenticate_device)],
) -> UserEntity:
    """Get the owner, for HTTP and WebSocket routes alike."""
    return device.user


async def close_when_signed_out(
    websocket: WebSocket, session_id: UUID, handler: GetDeviceHandler
) -> None:
    """Close an open WebSocket once its device has been removed.

    Devices can be removed from the command line, a separate process, so this polls.
    """
    try:
        while True:
            await handler.handle(GetDeviceQuery(device_session_id=session_id))
            await asyncio.sleep(_SESSION_CHECK_SECONDS)
    except NotFoundError:
        await websocket.close(code=WS_SIGNED_OUT, reason="Signed out")


def build_synthetic_user(user_id: UUID) -> UserEntity:
    """Build a synthetic user for system-driven flows."""
    return UserEntity(id=user_id)

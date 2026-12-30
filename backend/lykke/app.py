import os
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from typing import Never
from uuid import UUID

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger
from redis import asyncio as aioredis  # type: ignore

from lykke.application.events import register_all_handlers
from lykke.core.config import settings
from lykke.core.exceptions import BaseError
from lykke.core.observability import init_sentry_fastapi
from lykke.core.utils import youtube
from lykke.domain.entities import UserEntity
from lykke.infrastructure.gateways import RedisPubSubGateway
from lykke.infrastructure.repository_factories import SqlAlchemyReadOnlyRepositoryFactory
from lykke.infrastructure.unauthenticated import UnauthenticatedIdentityAccess
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.api.routers import public_router, router
from lykke.presentation.api.routers.dependencies.user import authenticate_device
from lykke.presentation.handler_factory import build_domain_event_handler
from lykke.presentation.workers.tasks.post_commit_workers import WorkersToSchedule
from lykke.presentation.workers.tasks.registry import WorkerRegistry


def is_testing() -> bool:
    """Check if the application is running in a test environment."""
    return "pytest" in sys.modules or os.getenv("ENV_FILE", "").endswith(".test")


logger.remove()
logger.add(
    sys.stdout,
    colorize=True,
    format="<green>{time}</green> <level>{message}</level>",
)


@asynccontextmanager
async def init_lifespan(fastapi_app: FastAPI) -> AsyncIterator[Never]:
    """
    Lifespan context manager for FastAPI application.
    """
    # Create Redis connection pool for shared use across all gateway instances
    redis_pool = aioredis.ConnectionPool.from_url(
        settings.REDIS_URL,
        max_connections=settings.REDIS_MAX_CONNECTIONS,
        encoding="utf-8",
        decode_responses=False,  # We'll handle decoding manually
    )
    logger.info(
        f"Created Redis connection pool (max_connections={settings.REDIS_MAX_CONNECTIONS})"
    )

    # Store the pool in app state for dependency injection
    fastapi_app.state.redis_pool = redis_pool

    # Initialize Redis PubSub gateway with shared connection pool
    pubsub_gateway = RedisPubSubGateway(redis_pool=redis_pool)

    # Auto-register all domain event handlers
    ro_repo_factory = SqlAlchemyReadOnlyRepositoryFactory()
    uow_factory = SqlAlchemyUnitOfWorkFactory(
        pubsub_gateway=pubsub_gateway,
        workers_to_schedule_factory=lambda: WorkersToSchedule(WorkerRegistry()),
    )

    async def _load_user(user_id: UUID) -> UserEntity | None:
        identity_access = UnauthenticatedIdentityAccess()
        return await identity_access.get_user_by_id(user_id)

    register_all_handlers(
        ro_repo_factory=ro_repo_factory,
        uow_factory=uow_factory,
        user_loader=_load_user,
        handler_factory=build_domain_event_handler,
    )
    from lykke.application.events.handlers.base import DomainEventHandler

    logger.info(
        f"Registered {len(DomainEventHandler._handler_classes)} domain event handler class(es)"
    )

    yield  # type: ignore

    # Clean up Redis connection pool on shutdown
    await pubsub_gateway.close()
    # Disconnect all connections in the pool
    redis_pool.disconnect()
    logger.info("Closed Redis connection pool")

    if not is_testing():
        youtube.kill_current_player()


IS_DEVELOPMENT = settings.ENVIRONMENT == "development"

app = FastAPI(
    title="Lykke.day",
    description="API for managing calendar events",
    debug=settings.DEBUG,
    lifespan=init_lifespan,
    redirect_slashes=False,
    # The API docs are for development only: they'd be public otherwise.
    openapi_url="/openapi.json" if IS_DEVELOPMENT else None,
)

init_sentry_fastapi(app)


# The app is served from the same address as the API, so other sites get no access.
# In development, any port on this machine may call it.
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.WEB_DOMAIN.rstrip("/")],
    allow_origin_regex=(
        r"http://(localhost|127\.0\.0\.1)(:\d+)?" if IS_DEVELOPMENT else None
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Reachable without signing in. Think twice before adding anything here.
app.include_router(public_router, prefix=settings.API_PREFIX)

# Everything else needs a signed-in device.
app.include_router(
    router,
    prefix=settings.API_PREFIX,
    dependencies=[Depends(authenticate_device)],
)


@app.exception_handler(BaseError)
async def custom_exception_handler(_request: Request, exc: BaseError) -> JSONResponse:
    """Handle custom application exceptions."""
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": exc.message},
    )


@app.get("/health")
def health_check() -> dict[str, str]:
    """
    Health check endpoint.
    """

    return {"status": "healthy"}

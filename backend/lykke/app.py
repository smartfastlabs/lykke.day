import asyncio
import os
import sys
from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import Depends, FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from loguru import logger

from lykke.application.events import register_all_handlers
from lykke.core.config import app_config
from lykke.core.exceptions import BaseError
from lykke.core.observability import init_sentry_fastapi
from lykke.infrastructure.gateways import (
    CredentialsFile,
    InMemoryPubSubGateway,
    UserSettingsFile,
)
from lykke.infrastructure.repository_factories import (
    SqlAlchemyReadOnlyRepositoryFactory,
)
from lykke.infrastructure.single_instance import only_instance
from lykke.infrastructure.unit_of_work import SqlAlchemyUnitOfWorkFactory
from lykke.presentation.api.routers import public_router, router
from lykke.presentation.api.routers.dependencies.device import authenticate_device
from lykke.presentation.background import BackgroundRunner, Scheduler
from lykke.presentation.handler_factory import build_domain_event_handler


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
async def init_lifespan(fastapi_app: FastAPI) -> AsyncIterator[None]:
    """Share what everything in this process uses, and run the background work."""
    with only_instance():
        user_settings_file = UserSettingsFile()
        # Say so right away if somebody made a mistake in one of these.
        user_settings_file.get()
        CredentialsFile().get()

        pubsub_gateway = InMemoryPubSubGateway()
        background = BackgroundRunner(pubsub_gateway)
        fastapi_app.state.pubsub_gateway = pubsub_gateway
        fastapi_app.state.background = background

        register_all_handlers(
            ro_repo_factory=SqlAlchemyReadOnlyRepositoryFactory(),
            uow_factory=SqlAlchemyUnitOfWorkFactory(
                pubsub_gateway=pubsub_gateway, background=background
            ),
            user_settings_store=user_settings_file,
            handler_factory=build_domain_event_handler,
        )

        # Tests start background work themselves.
        scheduler = (
            None if is_testing() else asyncio.create_task(Scheduler(background).run())
        )
        try:
            yield
        finally:
            if scheduler is not None:
                scheduler.cancel()
            await background.stop()


IS_DEVELOPMENT = app_config.ENVIRONMENT == "development"

app = FastAPI(
    title="Lykke.day",
    description="API for managing calendar events",
    debug=app_config.DEBUG,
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
    allow_origins=[app_config.WEB_DOMAIN.rstrip("/")],
    allow_origin_regex=(
        r"http://(localhost|127\.0\.0\.1)(:\d+)?" if IS_DEVELOPMENT else None
    ),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Reachable without signing in. Think twice before adding anything here.
app.include_router(public_router, prefix=app_config.API_PREFIX)

# Everything else needs a signed-in device.
app.include_router(
    router,
    prefix=app_config.API_PREFIX,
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

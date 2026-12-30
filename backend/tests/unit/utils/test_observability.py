"""Unit tests for reporting errors to Sentry."""

from typing import Any

import pytest
import sentry_sdk
from fastapi import FastAPI
from sentry_sdk.integrations.asgi import SentryAsgiMiddleware

from lykke.core.config import app_config
from lykke.core.observability import init_sentry_fastapi


@pytest.mark.parametrize("dsn", ["", "https://key@sentry.example.com/1"])
def test_errors_are_only_reported_when_asked_to(
    monkeypatch: pytest.MonkeyPatch, dsn: str
) -> None:
    started: list[dict[str, Any]] = []
    monkeypatch.setattr(sentry_sdk, "init", lambda **options: started.append(options))
    monkeypatch.setitem(vars(app_config), "SENTRY_DSN", dsn)
    app = FastAPI()

    init_sentry_fastapi(app)

    assert [options["dsn"] for options in started] == [dsn] * bool(dsn)
    assert [item.cls for item in app.user_middleware] == [SentryAsgiMiddleware] * bool(
        dsn
    )

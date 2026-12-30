"""Signing in to Google from the machine Lykke runs on.

Everyone uses a Google client of their own, so there is no Lykke app at Google that could
see anybody's calendar or be shut down for everyone at once. Google sends its answer to a
temporary port on this machine, which is why none of this can be done over the API.
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from google.auth.exceptions import GoogleAuthError
from google_auth_oauthlib.flow import InstalledAppFlow
from oauthlib.oauth2 import OAuth2Error  # type: ignore[import-untyped]

from lykke.application.gateways.google_sign_in_protocol import (
    GoogleSignInGatewayProtocol,
)
from lykke.core.exceptions import GoogleConnectionError
from lykke.domain.entities import AuthTokenEntity

if TYPE_CHECKING:
    from uuid import UUID

CLIENT_FILE = Path(__file__).resolve().parents[3] / "google-client.json"
SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]

_SUCCESS_PAGE = "Google is connected to Lykke. You can close this page."


class GoogleSignInGateway(GoogleSignInGatewayProtocol):
    """Signs in with the Google client saved on this machine."""

    def has_client(self) -> bool:
        """Whether a Google client was saved."""
        return CLIENT_FILE.exists()

    def save_client(self, config: dict[str, Any]) -> None:
        """Save a Google client where only this user can read it."""
        CLIENT_FILE.unlink(missing_ok=True)
        CLIENT_FILE.touch(mode=0o600)
        CLIENT_FILE.write_text(json.dumps(config))

    async def sign_in(
        self, user_id: UUID, *, open_browser: bool, port: int
    ) -> AuthTokenEntity:
        """Let the owner sign in with their browser, and return what Google grants."""
        try:
            return await asyncio.to_thread(
                self._sign_in_sync, user_id, open_browser=open_browser, port=port
            )
        except OAuth2Error as error:
            raise GoogleConnectionError(
                f"Google didn't give access ({error.error})"
            ) from error
        except (GoogleAuthError, OSError) as error:
            raise GoogleConnectionError(
                f"Couldn't connect to Google: {error}"
            ) from error

    @staticmethod
    def _sign_in_sync(
        user_id: UUID, *, open_browser: bool, port: int
    ) -> AuthTokenEntity:
        flow = InstalledAppFlow.from_client_secrets_file(
            str(CLIENT_FILE),
            SCOPES,
            # PKCE: another program on this machine can't use an answer meant for us.
            autogenerate_code_verifier=True,
        )
        credentials = flow.run_local_server(
            host="127.0.0.1",
            port=port,
            open_browser=open_browser,
            authorization_prompt_message="Open this address to sign in:\n\n{url}\n",
            success_message=_SUCCESS_PAGE,
            # Without these, Google only grants access for an hour.
            access_type="offline",
            prompt="consent select_account",
        )
        return AuthTokenEntity(
            user_id=user_id,
            platform="google",
            token=credentials.token,
            refresh_token=credentials.refresh_token,
            token_uri=credentials.token_uri,
            client_id=credentials.client_id,
            client_secret=credentials.client_secret,
            scopes=list(credentials.scopes or SCOPES),
            expires_at=credentials.expiry,
        )

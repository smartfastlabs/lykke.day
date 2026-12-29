"""Signing in to Google from the machine Lykke runs on.

Everyone uses a Google client of their own, so there is no Lykke app at Google that could
see anybody's calendar or be shut down for everyone at once. Google sends its answer to a
temporary port on this machine, which is why none of this can be done over the API.
"""

from __future__ import annotations

import json
from pathlib import Path
from typing import TYPE_CHECKING, Any

from google_auth_oauthlib.flow import InstalledAppFlow

from lykke.domain.entities import AuthTokenEntity

if TYPE_CHECKING:
    from uuid import UUID

CLIENT_FILE = Path(__file__).resolve().parents[2] / "google-client.json"
SCOPES = ["https://www.googleapis.com/auth/calendar.readonly"]

_SUCCESS_PAGE = "Google is connected to Lykke. You can close this page."


class ClientFileError(Exception):
    """The file isn't one that Google offers for a desktop app."""


def save_client_file(downloaded: Path) -> None:
    """Check the file downloaded from Google and keep a private copy."""
    try:
        content: Any = json.loads(downloaded.read_text())
    except OSError as error:
        raise ClientFileError(f"Can't read {downloaded}: {error.strerror}") from error
    except ValueError as error:
        raise ClientFileError(f"{downloaded.name} isn't a JSON file") from error

    if isinstance(content, dict) and "web" in content:
        raise ClientFileError(
            "This client was made for a web application. Create one with the "
            'application type "Desktop app" instead'
        )
    client = content.get("installed") if isinstance(content, dict) else None
    if not isinstance(client, dict) or not all(
        isinstance(client.get(key), str) for key in ("client_id", "client_secret")
    ):
        raise ClientFileError(f"{downloaded.name} isn't a Google client file")

    CLIENT_FILE.unlink(missing_ok=True)
    CLIENT_FILE.touch(mode=0o600)
    CLIENT_FILE.write_text(json.dumps(content))


def sign_in(user_id: UUID, *, open_browser: bool, port: int) -> AuthTokenEntity:
    """Let the owner sign in with their browser, and return what Google grants."""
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

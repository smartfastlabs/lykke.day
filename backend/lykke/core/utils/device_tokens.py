"""Tokens that identify a signed-in device."""

import hashlib
import secrets


def generate_device_token() -> str:
    """Return a new token. Only its hash is stored, so it can't be recovered later."""
    return secrets.token_urlsafe(32)


def hash_device_token(token: str) -> str:
    # Tokens carry 256 random bits, so a fast unsalted hash is enough.
    return hashlib.sha256(token.encode("utf-8")).hexdigest()

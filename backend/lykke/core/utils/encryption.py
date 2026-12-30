"""Helpers for encrypting sensitive text at rest."""

from __future__ import annotations

from cryptography.fernet import Fernet, InvalidToken

ENCRYPTION_PREFIX = "enc:"


def encrypt_text(value: str | None, key: str) -> str | None:
    """Encrypt plaintext into a prefixed ciphertext string."""
    if value is None:
        return None
    if value.startswith(ENCRYPTION_PREFIX):
        return value
    fernet = Fernet(key)
    token = fernet.encrypt(value.encode("utf-8")).decode("utf-8")
    return f"{ENCRYPTION_PREFIX}{token}"


def decrypt_text(value: str | None, key: str) -> str | None:
    """Decrypt a prefixed ciphertext string, or pass through plaintext."""
    if value is None:
        return None
    if not value.startswith(ENCRYPTION_PREFIX):
        return value
    fernet = Fernet(key)
    token = value[len(ENCRYPTION_PREFIX) :]
    try:
        return fernet.decrypt(token.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise RuntimeError("Failed to decrypt brain dump content.") from exc

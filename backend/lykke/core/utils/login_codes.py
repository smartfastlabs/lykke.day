"""One-time codes that sign a new device in."""

import hashlib
import secrets

# No 0/o, 1/i/l or u: easy to read off one screen and type on another.
_ALPHABET = "23456789abcdefghjkmnpqrstvwxyz"
_GROUPS = 2
_GROUP_LENGTH = 4


def generate_login_code() -> str:
    """Return a new code such as ``k7m2-p9xd`` (about 39 bits).

    That is far too many to try in the few minutes that a code works.
    """
    return "-".join(
        "".join(secrets.choice(_ALPHABET) for _ in range(_GROUP_LENGTH))
        for _ in range(_GROUPS)
    )


def hash_login_code(code: str) -> str:
    """Hash a code, ignoring case, dashes and spaces so phone keyboards don't get in the way."""
    # A slow hash wouldn't add much: the code is worthless before anyone could crack it.
    normalized = "".join(c for c in code.lower() if c.isalnum())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()

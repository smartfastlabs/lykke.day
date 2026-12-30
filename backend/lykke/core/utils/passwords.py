"""Password generation and hashing."""

import secrets

import bcrypt

# No 0/o, 1/i/l or u: easy to read off a terminal and type on a phone.
_ALPHABET = "23456789abcdefghjkmnpqrstvwxyz"
_GROUPS = 4
_GROUP_LENGTH = 5


def generate_password() -> str:
    """Return a new password such as ``k7m2p-x9dqr-4hswt-n8vbc`` (about 98 bits)."""
    return "-".join(
        "".join(secrets.choice(_ALPHABET) for _ in range(_GROUP_LENGTH))
        for _ in range(_GROUPS)
    )


def _normalize(password: str) -> bytes:
    """Ignore case, dashes and spaces so phone keyboards don't get in the way."""
    return "".join(c for c in password.lower() if c.isalnum()).encode("utf-8")[:72]


def hash_password(password: str) -> str:
    return bcrypt.hashpw(_normalize(password), bcrypt.gensalt()).decode("ascii")


def verify_password(password: str, hashed: str) -> bool:
    try:
        return bcrypt.checkpw(_normalize(password), hashed.encode("ascii"))
    except ValueError:
        return False

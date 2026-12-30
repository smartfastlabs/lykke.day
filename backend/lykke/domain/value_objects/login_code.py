"""The code that signs the next device in."""

from __future__ import annotations

import hmac
from dataclasses import dataclass, field
from datetime import datetime, timedelta

from lykke.core.utils.login_codes import hash_login_code

from .base import BaseValueObject

LOGIN_CODE_LIFETIME = timedelta(minutes=10)


@dataclass(kw_only=True)
class LoginCode(BaseValueObject):
    """What a one-time code is checked against. Holds a hash of it, never the code."""

    code_hash: str = field(repr=False)
    expires_at: datetime

    @classmethod
    def create(cls, code: str, now: datetime) -> LoginCode:
        """Make a code work from now on, for a few minutes."""
        return cls(
            code_hash=hash_login_code(code), expires_at=now + LOGIN_CODE_LIFETIME
        )

    def accepts(self, code: str, now: datetime) -> bool:
        """Whether this is the code, and still in time."""
        is_same = hmac.compare_digest(hash_login_code(code), self.code_hash)
        return is_same and now < self.expires_at


@dataclass(frozen=True, kw_only=True)
class NewLoginCode:
    """A code to show to whoever asked for it. It can't be shown again."""

    code: str = field(repr=False)
    expires_at: datetime

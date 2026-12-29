"""Auth schemas."""

from pydantic import Field

from .base import BaseSchema


class LoginSchema(BaseSchema):
    """The owner's password, the only thing needed to sign in."""

    password: str = Field(min_length=1, max_length=200)

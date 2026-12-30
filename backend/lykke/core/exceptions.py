from typing import Self


class BaseError(Exception):
    status_code: int = 400
    _message: str = "An error occurred"

    def __init__(self: Self, message: str | None = None) -> None:
        self.message = message or self._message
        super().__init__(self.message)


class NotFoundError(BaseError):
    status_code = 404
    _message = "Resource not found"


class PushNotificationError(BaseError):
    status_code = 500
    _message = "Failed to send push notification"


class BadRequestError(BaseError):
    status_code = 400
    _message = "Invalid request"


class ConflictError(BaseError):
    status_code = 409
    _message = "Something else is still working on this"


class GoogleConnectionError(BaseError):
    """Google couldn't be reached, or didn't do what was asked."""

    status_code = 502
    _message = "Couldn't connect to Google"


class GoogleApiDisabledError(GoogleConnectionError):
    """The owner's Google client isn't allowed to use the Calendar API."""

    _message = "The Google Calendar API is turned off"


class AuthenticationError(BaseError):
    status_code = 403
    _message = "Authentication failed"


class AuthorizationError(BaseError):
    status_code = 401
    _message = "Access denied"


class ServerError(BaseError):
    status_code = 500
    _message = "An internal server error occurred"


class SyncTokenExpiredError(BaseError):
    """The provider no longer knows what changed since last time."""

    status_code = 409
    _message = "Everything has to be read again"


class TokenExpiredError(BaseError):
    status_code = 401
    _message = "Token has expired"


class DomainError(BaseError):
    """Error raised when a domain invariant is violated."""

    status_code = 400
    _message = "Domain rule violation"


class UserScopeRequiredError(BaseError):
    """Error raised when a user-scoped dependency is constructed without a user."""

    status_code = 500
    _message = "User scope is required"


__all__ = [
    "AuthenticationError",
    "AuthorizationError",
    "BadRequestError",
    "BaseError",
    "ConflictError",
    "DomainError",
    "GoogleApiDisabledError",
    "GoogleConnectionError",
    "NotFoundError",
    "PushNotificationError",
    "ServerError",
    "TokenExpiredError",
    "UserScopeRequiredError",
]

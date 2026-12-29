"""Sign-in for a single-owner install: one password, one session per device."""

from .devices import (
    COOKIE_MAX_AGE_SECONDS,
    COOKIE_NAME,
    AuthenticatedDevice,
    Device,
    authenticate_token,
    create_device_session,
    device_session_exists,
    list_devices,
    remove_all_devices,
    remove_device,
)
from .owner import (
    AlreadySetUpError,
    NotSetUpError,
    OwnerCandidate,
    list_owner_candidates,
    reset_owner_password,
    set_up_owner,
    verify_owner_password,
)

__all__ = [
    "COOKIE_MAX_AGE_SECONDS",
    "COOKIE_NAME",
    "AlreadySetUpError",
    "AuthenticatedDevice",
    "Device",
    "NotSetUpError",
    "OwnerCandidate",
    "authenticate_token",
    "create_device_session",
    "device_session_exists",
    "list_devices",
    "list_owner_candidates",
    "remove_all_devices",
    "remove_device",
    "reset_owner_password",
    "set_up_owner",
    "verify_owner_password",
]

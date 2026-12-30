"""Auth command handlers.

Only logging in, authenticating and removing a device are available over the API. Setting
up the owner and resetting the password happen on the machine Lykke runs on.
"""

from .authenticate_device import (
    AuthenticatedDevice,
    AuthenticateDeviceCommand,
    AuthenticateDeviceHandler,
)
from .log_in import LogInCommand, LogInHandler
from .remove_device import RemoveDeviceCommand, RemoveDeviceHandler
from .reset_password import ResetPasswordCommand, ResetPasswordHandler
from .set_up_owner import SetUpOwnerCommand, SetUpOwnerHandler

__all__ = [
    "AuthenticateDeviceCommand",
    "AuthenticateDeviceHandler",
    "AuthenticatedDevice",
    "LogInCommand",
    "LogInHandler",
    "RemoveDeviceCommand",
    "RemoveDeviceHandler",
    "ResetPasswordCommand",
    "ResetPasswordHandler",
    "SetUpOwnerCommand",
    "SetUpOwnerHandler",
]

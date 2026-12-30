"""Auth command handlers.

Setting Lykke up and signing every device out only happen on the machine Lykke runs on, not
over the API.
"""

from .authenticate_device import AuthenticateDeviceCommand, AuthenticateDeviceHandler
from .create_login_code import CreateLoginCodeCommand, CreateLoginCodeHandler
from .log_in import LogInCommand, LogInHandler
from .remove_all_devices import RemoveAllDevicesCommand, RemoveAllDevicesHandler
from .remove_device import RemoveDeviceCommand, RemoveDeviceHandler
from .rename_device import RenameDeviceCommand, RenameDeviceHandler
from .set_up import SetUpCommand, SetUpHandler

__all__ = [
    "AuthenticateDeviceCommand",
    "AuthenticateDeviceHandler",
    "CreateLoginCodeCommand",
    "CreateLoginCodeHandler",
    "LogInCommand",
    "LogInHandler",
    "RemoveAllDevicesCommand",
    "RemoveAllDevicesHandler",
    "RemoveDeviceCommand",
    "RemoveDeviceHandler",
    "RenameDeviceCommand",
    "RenameDeviceHandler",
    "SetUpCommand",
    "SetUpHandler",
]

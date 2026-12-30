"""Gateway protocols for external services."""

from .google_protocol import GoogleCalendarGatewayProtocol
from .google_sign_in_protocol import GoogleSignInGatewayProtocol
from .lock_protocol import LockGatewayProtocol
from .pubsub_protocol import PubSubGatewayProtocol, PubSubSubscription
from .settings_store_protocol import CredentialsStoreProtocol, UserSettingsStoreProtocol
from .web_push_protocol import WebPushGatewayProtocol

__all__ = [
    "CredentialsStoreProtocol",
    "GoogleCalendarGatewayProtocol",
    "GoogleSignInGatewayProtocol",
    "LockGatewayProtocol",
    "PubSubGatewayProtocol",
    "PubSubSubscription",
    "UserSettingsStoreProtocol",
    "WebPushGatewayProtocol",
]

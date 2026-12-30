import json
from functools import lru_cache

import aiohttp
from loguru import logger
from webpush import WebPush, WebPushMessage, WebPushSubscription  # type: ignore

from lykke.application.gateways.web_push_protocol import WebPushGatewayProtocol
from lykke.core.config import app_config
from lykke.core.exceptions import PushNotificationError
from lykke.core.utils.serialization import dataclass_to_json_dict
from lykke.domain import value_objects
from lykke.domain.entities import PushSubscriptionEntity


@lru_cache(maxsize=1)
def _create_client() -> WebPush:
    return WebPush(
        public_key=app_config.VAPID_PUBLIC_KEY.encode(),
        private_key=app_config.VAPID_SECRET_KEY.encode(),
        subscriber=app_config.VAPID_CONTACT_EMAIL,
    )


async def send_notification(
    subscription: PushSubscriptionEntity,
    content: str | dict | value_objects.NotificationPayload,
) -> None:
    if isinstance(content, value_objects.NotificationPayload):
        content_dict = dataclass_to_json_dict(content)
        # Filter out None values for JSON
        filtered_content = {k: v for k, v in content_dict.items() if v is not None}
        content = json.dumps(filtered_content)
    elif isinstance(content, dict):
        content = json.dumps(content)

    message: WebPushMessage = _create_client().get(
        content,
        WebPushSubscription(
            endpoint=subscription.endpoint,
            keys={
                "p256dh": subscription.p256dh,
                "auth": subscription.auth,
            },
        ),
    )

    async with aiohttp.ClientSession() as session:
        response = await session.post(
            url=subscription.endpoint,
            data=message.encrypted,
            headers=message.headers,
        )
        if response.status == 410:
            # 410 Gone means subscription is no longer valid (user unsubscribed or expired).
            # Raise to let SendPushNotificationHandler mark the send as failed and clean up
            # the invalid subscription record.
            logger.warning(
                "Push subscription is no longer valid (410 Gone), "
                f"endpoint: {subscription.endpoint[:50]}..."
            )
            raise PushNotificationError(
                f"Failed to send push notification: {response.status} {response.reason}",
            )
        if not response.ok:
            raise PushNotificationError(
                f"Failed to send push notification: {response.status} {response.reason}",
            )


class WebPushGateway(WebPushGatewayProtocol):
    """Gateway that implements WebPushGatewayProtocol using infrastructure implementation."""

    async def send_notification(
        self,
        subscription: PushSubscriptionEntity,
        content: str | dict | value_objects.NotificationPayload,
    ) -> None:
        """Send a push notification to a subscription."""
        await send_notification(
            subscription=subscription,
            content=content,
        )

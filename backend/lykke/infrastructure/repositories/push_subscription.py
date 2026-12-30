from typing import Any

from lykke.domain import value_objects
from lykke.domain.entities import PushSubscriptionEntity
from lykke.infrastructure.database.tables import push_subscriptions_tbl

from .base import UserScopedBaseRepository


class PushSubscriptionRepository(
    UserScopedBaseRepository[PushSubscriptionEntity, value_objects.PushSubscriptionQuery]
):
    Object = PushSubscriptionEntity
    table = push_subscriptions_tbl
    QueryClass = value_objects.PushSubscriptionQuery

    @staticmethod
    def entity_to_row(push_subscription: PushSubscriptionEntity) -> dict[str, Any]:
        """Convert a PushSubscription entity to a database row dict."""
        row: dict[str, Any] = {
            "id": push_subscription.id,
            "user_id": push_subscription.user_id,
            "device_name": push_subscription.device_name,
            "endpoint": push_subscription.endpoint,
            "p256dh": push_subscription.p256dh,
            "auth": push_subscription.auth,
            "created_at": push_subscription.created_at,
        }

        return row

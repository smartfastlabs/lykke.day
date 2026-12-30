from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, BackgroundTasks, Depends, status

from lykke.application.commands.push_subscription import (
    CreatePushSubscriptionCommand,
    CreatePushSubscriptionHandler,
    DeletePushSubscriptionCommand,
    DeletePushSubscriptionHandler,
    SendPushNotificationCommand,
    SendPushNotificationHandler,
    UpdatePushSubscriptionCommand,
    UpdatePushSubscriptionHandler,
)
from lykke.application.queries.push_subscription import (
    GetApplicationServerKeyHandler,
    GetApplicationServerKeyQuery,
    GetPushSubscriptionHandler,
    GetPushSubscriptionQuery,
    SearchPushSubscriptionsHandler,
    SearchPushSubscriptionsQuery,
)
from lykke.domain import value_objects
from lykke.domain.entities import PushSubscriptionEntity
from lykke.presentation.api.schemas import (
    ApplicationServerKeySchema,
    PagedResponseSchema,
    PushSubscriptionCreateSchema,
    PushSubscriptionSchema,
    PushSubscriptionUpdateSchema,
    QuerySchema,
    SubscriptionTestPushSchema,
    TestPushSchema,
)
from lykke.presentation.api.schemas.mappers import map_push_subscription_to_schema

from .dependencies.factories import create_command_handler, create_query_handler
from .utils import build_search_query, create_paged_response, get_cleared_fields

router = APIRouter()


@router.post(
    "/subscriptions/", response_model=PagedResponseSchema[PushSubscriptionSchema]
)
async def search_subscriptions(
    query: QuerySchema[value_objects.PushSubscriptionQuery],
    handler: Annotated[
        SearchPushSubscriptionsHandler,
        Depends(create_query_handler(SearchPushSubscriptionsHandler)),
    ],
) -> PagedResponseSchema[PushSubscriptionSchema]:
    """Search push subscriptions with pagination and optional filters."""
    search_query = build_search_query(query, value_objects.PushSubscriptionQuery)
    result = await handler.handle(
        SearchPushSubscriptionsQuery(search_query=search_query)
    )
    return create_paged_response(result, map_push_subscription_to_schema)


@router.get("/subscriptions/{subscription_id}", response_model=PushSubscriptionSchema)
async def get_subscription(
    subscription_id: str,
    handler: Annotated[
        GetPushSubscriptionHandler,
        Depends(create_query_handler(GetPushSubscriptionHandler)),
    ],
) -> PushSubscriptionSchema:
    result = await handler.handle(
        GetPushSubscriptionQuery(push_subscription_id=UUID(subscription_id))
    )
    return map_push_subscription_to_schema(result)


@router.put("/subscriptions/{subscription_id}", response_model=PushSubscriptionSchema)
async def update_subscription(
    subscription_id: str,
    update_data: PushSubscriptionUpdateSchema,
    handler: Annotated[
        UpdatePushSubscriptionHandler,
        Depends(create_command_handler(UpdatePushSubscriptionHandler)),
    ],
) -> PushSubscriptionSchema:
    update_object = value_objects.PushSubscriptionUpdateObject(
        device_name=update_data.device_name,
        cleared=get_cleared_fields(update_data, value_objects.PushSubscriptionUpdateObject),
    )
    result = await handler.handle(
        UpdatePushSubscriptionCommand(
            subscription_id=UUID(subscription_id), update_data=update_object
        )
    )
    return map_push_subscription_to_schema(result)


@router.delete(
    "/subscriptions/{subscription_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_subscription(
    subscription_id: str,
    handler: Annotated[
        DeletePushSubscriptionHandler,
        Depends(create_command_handler(DeletePushSubscriptionHandler)),
    ],
) -> None:
    await handler.handle(
        DeletePushSubscriptionCommand(subscription_id=UUID(subscription_id))
    )


@router.get("/application-server-key/", response_model=ApplicationServerKeySchema)
async def get_application_server_key(
    handler: Annotated[
        GetApplicationServerKeyHandler,
        Depends(create_query_handler(GetApplicationServerKeyHandler)),
    ],
) -> ApplicationServerKeySchema:
    """Get the key that a browser needs to subscribe to notifications."""
    key = await handler.handle(GetApplicationServerKeyQuery())
    return ApplicationServerKeySchema(key=key)


@router.post("/subscribe/", response_model=PushSubscriptionSchema)
async def subscribe(
    background_tasks: BackgroundTasks,
    request: PushSubscriptionCreateSchema,
    create_handler: Annotated[
        CreatePushSubscriptionHandler,
        Depends(create_command_handler(CreatePushSubscriptionHandler)),
    ],
    send_handler: Annotated[
        SendPushNotificationHandler,
        Depends(create_command_handler(SendPushNotificationHandler)),
    ],
) -> PushSubscriptionSchema:
    subscription = PushSubscriptionEntity(
        device_name=request.device_name,
        endpoint=request.endpoint,
        p256dh=request.keys.p256dh,
        auth=request.keys.auth,
    )
    result = await create_handler.handle(
        CreatePushSubscriptionCommand(subscription=subscription)
    )

    background_tasks.add_task(
        send_handler.handle,
        SendPushNotificationCommand(
            subscriptions=[result],
            content={
                "title": "Notifications Enabled!",
                "body": "This device now gets notifications from Lykke.",
            },
        ),
    )

    return map_push_subscription_to_schema(result)


@router.post("/test-push/", response_model=TestPushSchema)
async def send_test_push(
    background_tasks: BackgroundTasks,
    search_handler: Annotated[
        SearchPushSubscriptionsHandler,
        Depends(create_query_handler(SearchPushSubscriptionsHandler)),
    ],
    send_handler: Annotated[
        SendPushNotificationHandler,
        Depends(create_command_handler(SendPushNotificationHandler)),
    ],
) -> TestPushSchema:
    """Send a test push notification to all user's subscribed devices.

    Returns:
        The number of devices that will receive the notification.
    """
    result = await search_handler.handle(SearchPushSubscriptionsQuery())

    if result.items:
        background_tasks.add_task(
            send_handler.handle,
            SendPushNotificationCommand(
                subscriptions=result.items,
                content={
                    "title": "Test Notification",
                    "body": "This is a test push notification from Lykke.day!",
                },
            ),
        )

    return TestPushSchema(device_count=len(result.items))


@router.post(
    "/subscriptions/{subscription_id}/test-push/",
    response_model=SubscriptionTestPushSchema,
)
async def send_test_push_to_subscription(
    subscription_id: str,
    background_tasks: BackgroundTasks,
    get_handler: Annotated[
        GetPushSubscriptionHandler,
        Depends(create_query_handler(GetPushSubscriptionHandler)),
    ],
    send_handler: Annotated[
        SendPushNotificationHandler,
        Depends(create_command_handler(SendPushNotificationHandler)),
    ],
) -> SubscriptionTestPushSchema:
    """Send a test push notification to a single subscription."""
    subscription = await get_handler.handle(
        GetPushSubscriptionQuery(push_subscription_id=UUID(subscription_id))
    )

    background_tasks.add_task(
        send_handler.handle,
        SendPushNotificationCommand(
            subscriptions=[subscription],
            content={
                "title": "Test Notification",
                "body": "This is a test push notification from Lykke.day!",
            },
        ),
    )

    return SubscriptionTestPushSchema(subscription_id=subscription.id)

"""Router for usecase configs."""

from typing import Annotated, Any
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status

from lykke.application.commands.usecase_config import (
    CreateUseCaseConfigCommand,
    CreateUseCaseConfigHandler,
    DeleteUseCaseConfigCommand,
    DeleteUseCaseConfigHandler,
)
from lykke.application.commands.user_check_in import UserStatusUseCaseHandler
from lykke.application.queries import (
    PreviewLLMSnapshotHandler,
    PreviewLLMSnapshotQuery,
    PreviewSystemPromptHandler,
    PreviewSystemPromptQuery,
)
from lykke.application.queries.usecase_config import (
    GetUseCaseConfigHandler,
    GetUseCaseConfigQuery,
)
from lykke.domain.entities import UserEntity
from lykke.presentation.api.schemas import (
    LLMRunResultSnapshotSchema,
    NotificationUseCaseConfigSchema,
    UserStatusCheckInPreviewSchema,
)
from lykke.presentation.api.schemas.mappers import map_llm_run_result_snapshot_to_schema

from .dependencies.factories import create_command_handler, create_query_handler
from .dependencies.user import get_current_user

router = APIRouter()


def _map_config_to_schema(
    *,
    config: dict[str, Any],
    rendered_prompt: str,
) -> NotificationUseCaseConfigSchema:
    user_amendments = config.get("user_amendments", [])
    if not isinstance(user_amendments, list):
        user_amendments = []
    send_acknowledgment = config.get("send_acknowledgment")
    if not isinstance(send_acknowledgment, bool):
        send_acknowledgment = None
    return NotificationUseCaseConfigSchema(
        user_amendments=user_amendments,
        rendered_prompt=rendered_prompt,
        send_acknowledgment=send_acknowledgment,
    )


@router.get(
    "/usecase-configs/{usecase:str}",
    response_model=NotificationUseCaseConfigSchema,
)
async def get_usecase_config(
    usecase: str,
    _user: Annotated[UserEntity, Depends(get_current_user)],
    query_handler: Annotated[GetUseCaseConfigHandler, Depends(create_query_handler(GetUseCaseConfigHandler))],
    prompt_handler: Annotated[
        PreviewSystemPromptHandler,
        Depends(create_query_handler(PreviewSystemPromptHandler)),
    ],
) -> NotificationUseCaseConfigSchema:
    """Get usecase config by usecase key."""
    config = await query_handler.handle(GetUseCaseConfigQuery(usecase=usecase))
    if config:
        rendered_prompt = await prompt_handler.handle(
            PreviewSystemPromptQuery(usecase=usecase)
        )

        return _map_config_to_schema(
            config=config.config,
            rendered_prompt=rendered_prompt,
        )
    raise HTTPException(
        status_code=status.HTTP_404_NOT_FOUND,
        detail=f"Usecase config '{usecase}' not found",
    )


@router.put(
    "/usecase-configs/{usecase:str}",
    response_model=NotificationUseCaseConfigSchema,
)
async def update_usecase_config(
    usecase: str,
    config_data: NotificationUseCaseConfigSchema,
    user: Annotated[UserEntity, Depends(get_current_user)],
    command_handler: Annotated[CreateUseCaseConfigHandler, Depends(create_command_handler(CreateUseCaseConfigHandler))],
    query_handler: Annotated[GetUseCaseConfigHandler, Depends(create_query_handler(GetUseCaseConfigHandler))],
    prompt_handler: Annotated[
        PreviewSystemPromptHandler,
        Depends(create_query_handler(PreviewSystemPromptHandler)),
    ],
) -> NotificationUseCaseConfigSchema:
    """Create or update usecase config."""
    existing_config = await query_handler.handle(GetUseCaseConfigQuery(usecase=usecase))
    config_dict = dict(existing_config.config) if existing_config else {}
    config_dict["user_amendments"] = config_data.user_amendments or []
    if config_data.send_acknowledgment is not None:
        config_dict["send_acknowledgment"] = config_data.send_acknowledgment

    await command_handler.handle(
        CreateUseCaseConfigCommand(
            user=user,
            usecase=usecase,
            config=config_dict,
        )
    )

    # Fetch and return the saved config using query handler
    saved_config = await query_handler.handle(GetUseCaseConfigQuery(usecase=usecase))
    if saved_config:
        rendered_prompt = await prompt_handler.handle(
            PreviewSystemPromptQuery(usecase=usecase)
        )

        return _map_config_to_schema(
            config=saved_config.config,
            rendered_prompt=rendered_prompt,
        )

    return config_data


@router.get(
    "/usecase-configs/{usecase:str}/llm-preview",
    response_model=LLMRunResultSnapshotSchema | None,
)
async def get_llm_snapshot_preview(
    usecase: str,
    _user: Annotated[UserEntity, Depends(get_current_user)],
    query_handler: Annotated[PreviewLLMSnapshotHandler, Depends(create_query_handler(PreviewLLMSnapshotHandler))],
) -> LLMRunResultSnapshotSchema | None:
    """Build a synthetic LLM snapshot preview for a usecase."""
    snapshot = await query_handler.handle(PreviewLLMSnapshotQuery(usecase=usecase))
    if snapshot is None:
        return None
    return map_llm_run_result_snapshot_to_schema(snapshot)


@router.post(
    "/usecase-configs/user_status_use_case/checkin-preview",
    response_model=UserStatusCheckInPreviewSchema | None,
)
async def get_user_status_checkin_preview(
    handler: Annotated[
        UserStatusUseCaseHandler,
        Depends(create_command_handler(UserStatusUseCaseHandler)),
    ],
) -> UserStatusCheckInPreviewSchema | None:
    """Run user status use case and return generated check-in without saving."""
    preview = await handler.preview_generated_checkin()
    if preview is None:
        return None
    return UserStatusCheckInPreviewSchema(text=preview.text, scores=preview.scores)


@router.delete(
    "/usecase-configs/{usecase_config_id}", status_code=status.HTTP_204_NO_CONTENT
)
async def delete_usecase_config(
    usecase_config_id: UUID,
    handler: Annotated[DeleteUseCaseConfigHandler, Depends(create_command_handler(DeleteUseCaseConfigHandler))],
) -> None:
    """Delete a usecase config."""
    await handler.handle(
        DeleteUseCaseConfigCommand(usecase_config_id=usecase_config_id)
    )

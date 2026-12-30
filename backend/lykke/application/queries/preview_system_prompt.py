"""Query for rendering the system prompt of a usecase."""

from dataclasses import dataclass

from lykke.application.llm.prompt_rendering import render_system_prompt
from lykke.application.queries.base import BaseQueryHandler, Query
from lykke.application.repositories import UseCaseConfigRepositoryReadOnlyProtocol


@dataclass(frozen=True)
class PreviewSystemPromptQuery(Query):
    """Query to render the system prompt of a usecase."""

    usecase: str


class PreviewSystemPromptHandler(BaseQueryHandler[PreviewSystemPromptQuery, str]):
    """Renders the system prompt that a usecase would send to the LLM."""

    usecase_config_ro_repo: UseCaseConfigRepositoryReadOnlyProtocol

    async def handle(self, query: PreviewSystemPromptQuery) -> str:
        """Render the system prompt, including the user's amendments."""
        return await render_system_prompt(
            usecase=query.usecase,
            user_settings=self.user_settings,
            usecase_config_ro_repo=self.usecase_config_ro_repo,
        )

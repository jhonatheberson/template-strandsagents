from __future__ import annotations

from strands import Agent

from src.config.logging import get_logger
from src.config.settings import get_settings
from src.models.schemas import AgentResponse
from src.prompts.reasoning_prompts import (
    REASONING_SYSTEM_PROMPT,
    build_fallback_prompt,
    build_reasoning_with_context_prompt,
    build_reasoning_without_context_prompt,
)
from src.services.bedrock_client import create_bedrock_model

logger = get_logger(__name__)


class ReasoningAgent:
    """Agent responsible for generating final user-facing responses.

    Receives context (optionally from the Retriever) and synthesizes answers.
    Never accesses external sources directly.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._max_tokens = settings.agent_tokens.reasoning_max_tokens
        self._model = create_bedrock_model(max_tokens=self._max_tokens)

        self._agent = Agent(
            model=self._model,
            system_prompt=REASONING_SYSTEM_PROMPT,
            tools=[],
            callback_handler=None,
        )

    def respond_with_context(self, user_query: str, context: str) -> AgentResponse:
        """Generate a response using retrieved context from the knowledge base."""
        logger.info("reasoning_agent_with_context", query=user_query[:100], context_len=len(context))

        prompt = build_reasoning_with_context_prompt(context=context, user_query=user_query)

        try:
            result = self._agent(prompt)
            content = str(result)

            logger.info("reasoning_agent_complete", mode="with_context", response_len=len(content))
            return AgentResponse(
                content=content,
                agent_name="reasoning",
                metadata={"mode": "rag", "context_length": len(context)},
            )
        except Exception as exc:
            logger.exception("reasoning_agent_error", mode="with_context")
            return AgentResponse(
                content=f"An error occurred while generating the response: {exc}",
                agent_name="reasoning",
                success=False,
            )

    def respond_without_context(self, user_query: str) -> AgentResponse:
        """Generate a response using only the model's general knowledge."""
        logger.info("reasoning_agent_no_context", query=user_query[:100])

        prompt = build_reasoning_without_context_prompt(user_query=user_query)

        try:
            result = self._agent(prompt)
            content = str(result)

            logger.info("reasoning_agent_complete", mode="general", response_len=len(content))
            return AgentResponse(
                content=content,
                agent_name="reasoning",
                metadata={"mode": "general"},
            )
        except Exception as exc:
            logger.exception("reasoning_agent_error", mode="general")
            return AgentResponse(
                content=f"An error occurred while generating the response: {exc}",
                agent_name="reasoning",
                success=False,
            )

    def respond_with_fallback(self, user_query: str, fallback_reason: str) -> AgentResponse:
        """Generate a response when RAG retrieval failed or was irrelevant."""
        logger.info("reasoning_agent_fallback", query=user_query[:100], reason=fallback_reason)

        prompt = build_fallback_prompt(user_query=user_query, fallback_reason=fallback_reason)

        try:
            result = self._agent(prompt)
            content = str(result)

            logger.info("reasoning_agent_complete", mode="fallback", response_len=len(content))
            return AgentResponse(
                content=content,
                agent_name="reasoning",
                metadata={"mode": "fallback", "reason": fallback_reason},
            )
        except Exception as exc:
            logger.exception("reasoning_agent_error", mode="fallback")
            return AgentResponse(
                content=f"An error occurred while generating the response: {exc}",
                agent_name="reasoning",
                success=False,
            )

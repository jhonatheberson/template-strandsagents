from __future__ import annotations

from functools import lru_cache

import boto3
from strands.models.bedrock import BedrockModel

from src.config.logging import get_logger
from src.config.settings import get_settings

logger = get_logger(__name__)


def _build_session() -> boto3.Session:
    settings = get_settings()
    kwargs: dict[str, str] = {"region_name": settings.aws.region}
    if settings.aws.profile:
        kwargs["profile_name"] = settings.aws.profile
    return boto3.Session(**kwargs)


@lru_cache
def get_bedrock_runtime_client():
    """Shared Bedrock Runtime client for direct API calls."""
    session = _build_session()
    client = session.client("bedrock-agent-runtime")
    logger.info("bedrock_agent_runtime_client_created", region=get_settings().aws.region)
    return client


def create_bedrock_model(
    model_id: str | None = None,
    max_tokens: int | None = None,
    temperature: float | None = None,
) -> BedrockModel:
    """Create a BedrockModel instance for use with Strands Agents.

    Falls back to settings defaults for any unspecified parameter.
    """
    settings = get_settings()
    session = _build_session()

    model = BedrockModel(
        model_id=model_id or settings.bedrock.model_id,
        max_tokens=max_tokens or settings.bedrock.max_tokens,
        temperature=temperature or settings.bedrock.temperature,
        boto_session=session,
    )

    logger.info(
        "bedrock_model_created",
        model_id=model_id or settings.bedrock.model_id,
        max_tokens=max_tokens or settings.bedrock.max_tokens,
    )
    return model

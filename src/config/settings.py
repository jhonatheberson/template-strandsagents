from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class AWSSettings(BaseSettings):
    region: str = "us-east-1"
    profile: str | None = None

    model_config = SettingsConfigDict(env_prefix="AWS_")


class BedrockSettings(BaseSettings):
    model_id: str = "us.anthropic.claude-sonnet-4-20250514-v1:0"
    max_tokens: int = 4096
    temperature: float = 0.3

    model_config = SettingsConfigDict(env_prefix="BEDROCK_")


class RAGSettings(BaseSettings):
    knowledge_base_id: str = ""
    max_results: int = 5
    min_relevance_score: float = 0.2
    relevance_threshold: float = 0.3

    model_config = SettingsConfigDict(env_prefix="RAG_")


class AgentTokenLimits(BaseSettings):
    orchestrator_max_tokens: int = 2048
    retriever_max_tokens: int = 2048
    reasoning_max_tokens: int = 4096
    tool_agent_max_tokens: int = 1024

    model_config = SettingsConfigDict(env_prefix="")


class FallbackSettings(BaseSettings):
    on_rag_failure: bool = True
    agent_timeout_seconds: int = 30

    model_config = SettingsConfigDict(env_prefix="FALLBACK_")


class LoggingSettings(BaseSettings):
    log_level: str = "INFO"
    log_format: str = "json"

    model_config = SettingsConfigDict(env_prefix="")


class Settings(BaseSettings):
    aws: AWSSettings = AWSSettings()
    bedrock: BedrockSettings = BedrockSettings()
    rag: RAGSettings = RAGSettings()
    agent_tokens: AgentTokenLimits = AgentTokenLimits()
    fallback: FallbackSettings = FallbackSettings()
    logging: LoggingSettings = LoggingSettings()

    # Top-level aliases for backwards compatibility
    knowledge_base_id: str = ""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    def model_post_init(self, __context: object) -> None:
        if self.knowledge_base_id and not self.rag.knowledge_base_id:
            self.rag.knowledge_base_id = self.knowledge_base_id


@lru_cache
def get_settings() -> Settings:
    return Settings()

from __future__ import annotations

from enum import StrEnum
from typing import Any

from pydantic import BaseModel, Field


class IntentType(StrEnum):
    RAG_QUERY = "rag_query"
    GENERAL_QUERY = "general_query"
    TOOL_ACTION = "tool_action"
    CLARIFICATION_NEEDED = "clarification_needed"


class IntentClassification(BaseModel):
    intent: IntentType
    confidence: float = Field(ge=0.0, le=1.0)
    reasoning: str = ""
    requires_rag: bool = False
    requires_tool: str | None = None


class RetrievedDocument(BaseModel):
    content: str
    source: str = ""
    score: float = 0.0
    metadata: dict[str, Any] = Field(default_factory=dict)


class RetrievalResult(BaseModel):
    documents: list[RetrievedDocument] = Field(default_factory=list)
    query_used: str = ""
    total_found: int = 0
    avg_relevance: float = 0.0
    is_relevant: bool = False
    fallback_triggered: bool = False


class AgentResponse(BaseModel):
    content: str
    agent_name: str
    success: bool = True
    metadata: dict[str, Any] = Field(default_factory=dict)
    trace_id: str = ""


class OrchestratorDecision(BaseModel):
    intent: IntentClassification
    pipeline: list[str] = Field(default_factory=list)
    context: dict[str, Any] = Field(default_factory=dict)

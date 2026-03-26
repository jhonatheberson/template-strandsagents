from __future__ import annotations

import json

from strands import Agent, tool

from src.config.logging import get_logger
from src.config.settings import get_settings
from src.models.schemas import RetrievalResult
from src.prompts.retriever_prompts import RETRIEVER_SYSTEM_PROMPT
from src.services.bedrock_client import create_bedrock_model
from src.services.rag_service import RAGService

logger = get_logger(__name__)


class RetrieverAgent:
    """Agent responsible for all RAG operations.

    This is the ONLY agent that interacts with the knowledge base.
    It retrieves documents, evaluates relevance, and assembles context —
    but never generates a final user-facing answer.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._rag_service = RAGService()
        self._max_tokens = settings.agent_tokens.retriever_max_tokens
        self._relevance_threshold = settings.rag.relevance_threshold

        self._model = create_bedrock_model(max_tokens=self._max_tokens)
        self._last_result: RetrievalResult | None = None

        @tool
        def search_knowledge_base(query: str, max_results: int = 5) -> str:
            """Search the knowledge base for documents relevant to the query.

            Args:
                query: The search query to find relevant documents.
                max_results: Maximum number of documents to retrieve.

            Returns:
                JSON string with retrieval results including documents and metadata.
            """
            result = self._rag_service.retrieve(query, max_results=max_results)
            self._last_result = result
            return json.dumps(
                {
                    "total_found": result.total_found,
                    "relevant_count": len(result.documents),
                    "avg_relevance": round(result.avg_relevance, 3),
                    "is_relevant": result.is_relevant,
                    "documents": [
                        {
                            "content": doc.content[:500],
                            "source": doc.source,
                            "score": round(doc.score, 3),
                        }
                        for doc in result.documents
                    ],
                },
                ensure_ascii=False,
            )

        self._search_tool = search_knowledge_base

        self._agent = Agent(
            model=self._model,
            system_prompt=RETRIEVER_SYSTEM_PROMPT,
            tools=[self._search_tool],
            callback_handler=None,
        )

    def retrieve(self, user_query: str) -> RetrievalResult:
        """Run the retrieval pipeline for a user query.

        Returns a RetrievalResult with documents and relevance metadata.
        """
        logger.info("retriever_agent_start", query=user_query[:100])

        instruction = (
            f"Search the knowledge base for information relevant to: {user_query}\n\n"
            "Use the search_knowledge_base tool. Return the raw results."
        )

        try:
            self._agent(instruction)

            if self._last_result is not None:
                result = self._last_result
                self._last_result = None
                logger.info(
                    "retriever_agent_complete",
                    relevant=result.is_relevant,
                    doc_count=len(result.documents),
                )
                return result

        except Exception:
            logger.exception("retriever_agent_error", query=user_query[:100])

        return RetrievalResult(query_used=user_query, fallback_triggered=True)

    def format_context(self, result: RetrievalResult) -> str:
        """Delegate context formatting to the RAG service."""
        return self._rag_service.format_context(result)

from __future__ import annotations

from typing import Any

from src.config.logging import get_logger
from src.config.settings import get_settings
from src.models.schemas import RetrievalResult, RetrievedDocument
from src.services.bedrock_client import get_bedrock_runtime_client

logger = get_logger(__name__)


class RAGService:
    """Encapsulates all RAG operations against AWS Bedrock Knowledge Bases.

    This is the ONLY service that should perform vector retrieval.
    No agent other than the RetrieverAgent should instantiate this.
    """

    def __init__(self, knowledge_base_id: str | None = None) -> None:
        settings = get_settings()
        self._kb_id = knowledge_base_id or settings.rag.knowledge_base_id
        self._max_results = settings.rag.max_results
        self._min_score = settings.rag.min_relevance_score
        self._relevance_threshold = settings.rag.relevance_threshold
        self._client = get_bedrock_runtime_client()

        if not self._kb_id:
            logger.warning("rag_service_no_kb_id", msg="Knowledge base ID not configured")

    def retrieve(self, query: str, max_results: int | None = None) -> RetrievalResult:
        """Perform vector search against the Bedrock Knowledge Base."""
        max_results = max_results or self._max_results

        logger.info("rag_retrieve_start", query=query[:100], max_results=max_results)

        if not self._kb_id:
            logger.error("rag_retrieve_no_kb", msg="Cannot retrieve without knowledge_base_id")
            return RetrievalResult(
                query_used=query,
                fallback_triggered=True,
            )

        try:
            response = self._client.retrieve(
                knowledgeBaseId=self._kb_id,
                retrievalQuery={"text": query},
                retrievalConfiguration={
                    "vectorSearchConfiguration": {
                        "numberOfResults": max_results,
                    }
                },
            )
            return self._parse_response(query, response)

        except Exception:
            logger.exception("rag_retrieve_error", query=query[:100])
            return RetrievalResult(
                query_used=query,
                fallback_triggered=True,
            )

    def _parse_response(self, query: str, response: dict[str, Any]) -> RetrievalResult:
        """Parse the Bedrock retrieve API response into our domain model."""
        results = response.get("retrievalResults", [])
        documents: list[RetrievedDocument] = []

        for result in results:
            score = result.get("score", 0.0)
            content_obj = result.get("content", {})
            content_body = content_obj.get("text", "")
            if not content_body and "byteContent" in content_obj:
                raw = content_obj["byteContent"]
                content_body = raw.decode("utf-8", errors="replace") if isinstance(raw, bytes) else str(raw)
            location = result.get("location", {})
            source = location.get("s3Location", {}).get("uri", "") if location.get("type") == "S3" else ""

            documents.append(
                RetrievedDocument(
                    content=content_body,
                    source=source,
                    score=score,
                    metadata=result.get("metadata", {}),
                )
            )

        relevant_docs = [d for d in documents if d.score >= self._min_score]
        avg_score = sum(d.score for d in relevant_docs) / len(relevant_docs) if relevant_docs else 0.0
        is_relevant = avg_score >= self._relevance_threshold and len(relevant_docs) > 0

        logger.info(
            "rag_retrieve_complete",
            total_found=len(documents),
            relevant_count=len(relevant_docs),
            avg_relevance=round(avg_score, 3),
            is_relevant=is_relevant,
        )

        return RetrievalResult(
            documents=relevant_docs,
            query_used=query,
            total_found=len(documents),
            avg_relevance=avg_score,
            is_relevant=is_relevant,
            fallback_triggered=not is_relevant,
        )

    def format_context(self, result: RetrievalResult, max_chars: int = 8000) -> str:
        """Format retrieved documents into a context string for the reasoning agent.

        Applies token budgeting by limiting total character count.
        """
        if not result.documents:
            return ""

        parts: list[str] = []
        char_count = 0

        for i, doc in enumerate(result.documents, 1):
            entry = f"[Document {i}] (relevance: {doc.score:.2f})\nSource: {doc.source}\n{doc.content}\n"
            if char_count + len(entry) > max_chars:
                break
            parts.append(entry)
            char_count += len(entry)

        return "\n---\n".join(parts)

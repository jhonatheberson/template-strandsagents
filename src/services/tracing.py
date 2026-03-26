from __future__ import annotations

import time
import uuid
from collections.abc import Generator
from contextlib import contextmanager
from dataclasses import dataclass, field
from typing import Any

from src.config.logging import get_logger

logger = get_logger(__name__)


@dataclass
class TraceSpan:
    name: str
    trace_id: str
    span_id: str = field(default_factory=lambda: uuid.uuid4().hex[:12])
    parent_span_id: str | None = None
    start_time: float = field(default_factory=time.monotonic)
    end_time: float | None = None
    metadata: dict[str, Any] = field(default_factory=dict)
    status: str = "ok"

    @property
    def duration_ms(self) -> float:
        if self.end_time is None:
            return 0.0
        return (self.end_time - self.start_time) * 1000


class RequestTracer:
    """Lightweight tracing for observability across the agent pipeline.

    Each user request gets a unique trace_id; each agent call gets a span.
    """

    def __init__(self) -> None:
        self.trace_id: str = uuid.uuid4().hex[:16]
        self.spans: list[TraceSpan] = []
        self._active_span: TraceSpan | None = None

    @contextmanager
    def span(self, name: str, **metadata: Any) -> Generator[TraceSpan, None, None]:
        """Create a traced span for an operation."""
        span = TraceSpan(
            name=name,
            trace_id=self.trace_id,
            parent_span_id=self._active_span.span_id if self._active_span else None,
            metadata=metadata,
        )
        previous = self._active_span
        self._active_span = span

        logger.info(
            "span_start",
            trace_id=self.trace_id,
            span_id=span.span_id,
            span_name=name,
            **metadata,
        )

        try:
            yield span
        except Exception as exc:
            span.status = "error"
            span.metadata["error"] = str(exc)
            raise
        finally:
            span.end_time = time.monotonic()
            self.spans.append(span)
            self._active_span = previous

            logger.info(
                "span_end",
                trace_id=self.trace_id,
                span_id=span.span_id,
                span_name=name,
                duration_ms=round(span.duration_ms, 2),
                status=span.status,
            )

    def summary(self) -> dict[str, Any]:
        """Return a summary of all spans in this trace."""
        return {
            "trace_id": self.trace_id,
            "total_spans": len(self.spans),
            "total_duration_ms": round(sum(s.duration_ms for s in self.spans), 2),
            "spans": [
                {
                    "name": s.name,
                    "duration_ms": round(s.duration_ms, 2),
                    "status": s.status,
                }
                for s in self.spans
            ],
        }

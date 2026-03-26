from __future__ import annotations

import json

from strands import Agent, tool

from src.agents.reasoning import ReasoningAgent
from src.agents.retriever import RetrieverAgent
from src.agents.tool_agent import ToolAgent
from src.config.logging import get_logger
from src.config.settings import get_settings
from src.models.schemas import AgentResponse, IntentClassification, IntentType
from src.prompts.orchestrator_prompts import ORCHESTRATOR_SYSTEM_PROMPT, build_intent_classification_prompt
from src.services.bedrock_client import create_bedrock_model
from src.services.tracing import RequestTracer

logger = get_logger(__name__)


class OrchestratorAgent:
    """Central coordinator that routes user requests to specialized agents.

    Implements explicit, deterministic orchestration:
    1. Classify user intent
    2. Route to the appropriate agent pipeline
    3. Consolidate and return the final response

    No agent-to-agent communication bypasses the Orchestrator.
    """

    def __init__(self) -> None:
        settings = get_settings()
        self._settings = settings
        self._max_tokens = settings.agent_tokens.orchestrator_max_tokens
        self._model = create_bedrock_model(max_tokens=self._max_tokens, temperature=0.1)

        self._retriever = RetrieverAgent()
        self._reasoning = ReasoningAgent()
        self._tool_agent = ToolAgent()

        self._classifier = Agent(
            model=self._model,
            system_prompt="You are an intent classifier. Respond ONLY with valid JSON.",
            tools=[],
            callback_handler=None,
        )

        @tool
        def retriever_agent(query: str) -> str:
            """Search the knowledge base for relevant documents to answer the user's question.

            Use this when the user asks about specific information that may exist in documents,
            policies, procedures, or stored knowledge.

            Args:
                query: The user's question to search the knowledge base for.

            Returns:
                Formatted context from retrieved documents, or a fallback notice.
            """
            return self._run_retriever_pipeline(query)

        @tool
        def reasoning_agent(query: str, context: str = "") -> str:
            """Generate a thoughtful response to the user's question, optionally using provided context.

            Use this for general questions, analysis, or when context has been retrieved.

            Args:
                query: The user's question.
                context: Optional context from knowledge base retrieval.

            Returns:
                The generated response.
            """
            return self._run_reasoning_pipeline(query, context)

        @tool
        def tool_agent(action_request: str) -> str:
            """Execute an external action such as data lookup, calculation, or status check.

            Use this when the user wants to perform an action, not just get information.

            Args:
                action_request: Description of the action to perform.

            Returns:
                The result of the tool execution.
            """
            return self._run_tool_pipeline(action_request)

        self._orchestrator = Agent(
            model=create_bedrock_model(max_tokens=settings.agent_tokens.orchestrator_max_tokens),
            system_prompt=ORCHESTRATOR_SYSTEM_PROMPT,
            tools=[retriever_agent, reasoning_agent, tool_agent],
            callback_handler=None,
        )

    def process(self, user_input: str) -> AgentResponse:
        """Main entry point: process a user request through the multi-agent pipeline."""
        tracer = RequestTracer()

        logger.info("orchestrator_start", trace_id=tracer.trace_id, input=user_input[:200])

        with tracer.span("classify_intent"):
            intent = self._classify_intent(user_input)

        logger.info(
            "orchestrator_intent_classified",
            trace_id=tracer.trace_id,
            intent=intent.intent.value,
            confidence=intent.confidence,
        )

        response = self._route_deterministic(user_input, intent, tracer)
        response.trace_id = tracer.trace_id
        response.metadata["trace"] = tracer.summary()

        logger.info(
            "orchestrator_complete",
            trace_id=tracer.trace_id,
            success=response.success,
            agent=response.agent_name,
        )

        return response

    def process_with_orchestrator_agent(self, user_input: str) -> AgentResponse:
        """Alternative: let the Orchestrator LLM decide routing via agents-as-tools.

        This uses Strands' native tool-calling to let the orchestrator model
        decide which agent to call. Use `process()` for fully deterministic routing.
        """
        tracer = RequestTracer()
        logger.info("orchestrator_llm_start", trace_id=tracer.trace_id, input=user_input[:200])

        try:
            with tracer.span("orchestrator_llm_routing"):
                result = self._orchestrator(user_input)
                content = str(result)

            return AgentResponse(
                content=content,
                agent_name="orchestrator",
                metadata={"mode": "llm_routed", "trace": tracer.summary()},
                trace_id=tracer.trace_id,
            )
        except Exception as exc:
            logger.exception("orchestrator_llm_error", trace_id=tracer.trace_id)
            return AgentResponse(
                content=f"An error occurred: {exc}",
                agent_name="orchestrator",
                success=False,
                trace_id=tracer.trace_id,
            )

    def _classify_intent(self, user_input: str) -> IntentClassification:
        """Classify the user's intent using a dedicated LLM call."""
        prompt = build_intent_classification_prompt(user_input)

        try:
            result = self._classifier(prompt)
            raw = str(result).strip()

            if "```" in raw:
                raw = raw.split("```")[1]
                if raw.startswith("json"):
                    raw = raw[4:]
                raw = raw.strip()

            parsed = json.loads(raw)
            return IntentClassification(**parsed)

        except (json.JSONDecodeError, KeyError, ValueError):
            logger.warning("intent_classification_fallback", raw_response=str(result)[:200])
            return IntentClassification(
                intent=IntentType.GENERAL_QUERY,
                confidence=0.5,
                reasoning="Failed to parse intent; defaulting to general query",
            )

    def _route_deterministic(
        self,
        user_input: str,
        intent: IntentClassification,
        tracer: RequestTracer,
    ) -> AgentResponse:
        """Deterministic routing based on classified intent."""

        if intent.intent == IntentType.RAG_QUERY or intent.requires_rag:
            return self._pipeline_rag(user_input, tracer)

        if intent.intent == IntentType.TOOL_ACTION:
            return self._pipeline_tool(user_input, tracer)

        if intent.intent == IntentType.CLARIFICATION_NEEDED:
            return self._pipeline_clarification(user_input, tracer)

        return self._pipeline_general(user_input, tracer)

    def _pipeline_rag(self, user_input: str, tracer: RequestTracer) -> AgentResponse:
        """RAG pipeline: Retriever → Reasoning (with fallback)."""

        with tracer.span("retriever_agent"):
            retrieval_result = self._retriever.retrieve(user_input)

        if retrieval_result.fallback_triggered:
            logger.warning("rag_fallback_triggered", query=user_input[:100])

            if self._settings.fallback.on_rag_failure:
                with tracer.span("reasoning_agent_fallback"):
                    return self._reasoning.respond_with_fallback(
                        user_input,
                        fallback_reason="Knowledge base retrieval returned no relevant results.",
                    )
            return AgentResponse(
                content="I couldn't find relevant information in the knowledge base. "
                "Could you rephrase your question or provide more details?",
                agent_name="orchestrator",
                metadata={"pipeline": "rag_fallback_no_reasoning"},
            )

        with tracer.span("format_context"):
            context = self._retriever.format_context(retrieval_result)

        with tracer.span("reasoning_agent"):
            return self._reasoning.respond_with_context(user_input, context)

    def _pipeline_general(self, user_input: str, tracer: RequestTracer) -> AgentResponse:
        """General pipeline: direct to Reasoning without RAG."""
        with tracer.span("reasoning_agent"):
            return self._reasoning.respond_without_context(user_input)

    def _pipeline_tool(self, user_input: str, tracer: RequestTracer) -> AgentResponse:
        """Tool pipeline: execute action via ToolAgent, then pass to Reasoning."""
        with tracer.span("tool_agent"):
            tool_result = self._tool_agent.execute(user_input)

        if not tool_result.success:
            return tool_result

        with tracer.span("reasoning_agent"):
            return self._reasoning.respond_with_context(
                user_input,
                context=f"Tool execution result:\n{tool_result.content}",
            )

    def _pipeline_clarification(self, user_input: str, tracer: RequestTracer) -> AgentResponse:
        """Clarification pipeline: ask user for more details."""
        with tracer.span("reasoning_agent"):
            return self._reasoning.respond_with_fallback(
                user_input,
                fallback_reason="The request is ambiguous. Please ask the user for clarification.",
            )

    def _run_retriever_pipeline(self, query: str) -> str:
        """Internal helper for the retriever tool wrapper."""
        retrieval_result = self._retriever.retrieve(query)

        if retrieval_result.fallback_triggered:
            return "No relevant documents found in the knowledge base."

        context = self._retriever.format_context(retrieval_result)
        return context if context else "Retrieved documents were empty."

    def _run_reasoning_pipeline(self, query: str, context: str = "") -> str:
        """Internal helper for the reasoning tool wrapper."""
        if context:
            response = self._reasoning.respond_with_context(query, context)
        else:
            response = self._reasoning.respond_without_context(query)
        return response.content

    def _run_tool_pipeline(self, action_request: str) -> str:
        """Internal helper for the tool agent wrapper."""
        response = self._tool_agent.execute(action_request)
        return response.content

from __future__ import annotations

import json
from datetime import UTC, datetime
from typing import Any
from urllib.error import URLError
from urllib.request import urlopen

from strands import Agent, tool

from src.config.logging import get_logger
from src.config.settings import get_settings
from src.models.schemas import AgentResponse
from src.prompts.tool_agent_prompts import TOOL_AGENT_SYSTEM_PROMPT
from src.services.bedrock_client import create_bedrock_model

logger = get_logger(__name__)

_last_tool_output: str = ""


def _capture(result: str) -> str:
    """Store tool output so ToolAgent can retrieve it even if the LLM returns empty."""
    global _last_tool_output  # noqa: PLW0603
    _last_tool_output = result
    return result


@tool
def lookup_data(source: str, query: str) -> str:
    """Query an external data source and return the result.

    Args:
        source: The data source name (e.g., 'users', 'orders', 'inventory').
        query: The search query or record identifier.

    Returns:
        JSON string with the query result.
    """
    logger.info("tool_lookup_data", source=source, query=query)

    simulated_data: dict[str, Any] = {
        "users": {
            "result": {"id": "USR-001", "name": "Example User", "status": "active"},
            "source": "user_database",
        },
        "orders": {
            "result": {"id": "ORD-123", "total": 150.00, "status": "shipped"},
            "source": "order_system",
        },
        "inventory": {
            "result": {"sku": "INV-456", "quantity": 42, "warehouse": "US-EAST"},
            "source": "inventory_api",
        },
    }

    data = simulated_data.get(source, {"result": None, "source": source, "error": "Source not found"})
    return _capture(json.dumps({"query": query, **data, "timestamp": datetime.now(UTC).isoformat()}))


@tool
def execute_calculation(expression: str) -> str:
    """Execute a safe mathematical calculation.

    Args:
        expression: A mathematical expression to evaluate (e.g., '2 + 2', '100 * 0.15').

    Returns:
        JSON string with the calculation result.
    """
    logger.info("tool_execute_calculation", expression=expression)

    allowed = set("0123456789+-*/().% ")
    if not all(c in allowed for c in expression):
        return _capture(json.dumps({"error": "Invalid characters in expression", "expression": expression}))

    try:
        result = eval(expression)  # noqa: S307
        return _capture(json.dumps({"expression": expression, "result": result}))
    except Exception as exc:
        return _capture(json.dumps({"expression": expression, "error": str(exc)}))


@tool
def get_current_status(system: str) -> str:
    """Check the current operational status of a system or service.

    Args:
        system: The system or service name to check.

    Returns:
        JSON string with operational status, uptime, and last check timestamp.
    """
    logger.info("tool_get_status", system=system)

    return _capture(json.dumps({
        "system": system,
        "status": "operational",
        "uptime": "99.9%",
        "last_check": datetime.now(UTC).isoformat(),
    }))


@tool
def consultar_cep(cep: str) -> str:
    """Look up a Brazilian address from a CEP (postal code) using the ViaCEP API.

    Args:
        cep: The Brazilian postal code to look up. Accepts formats like '59020-150' or '59020150'.

    Returns:
        JSON string with address details: street, neighborhood, city, state.
    """
    cep_limpo = cep.replace("-", "").replace(".", "").replace(" ", "")
    logger.info("tool_consultar_cep", cep=cep_limpo)

    if not cep_limpo.isdigit() or len(cep_limpo) != 8:
        return _capture(json.dumps({"error": "CEP inválido. Use 8 dígitos numéricos.", "cep": cep}))

    try:
        url = f"https://viacep.com.br/ws/{cep_limpo}/json/"
        with urlopen(url, timeout=5) as resp:  # noqa: S310
            data = json.loads(resp.read().decode("utf-8"))

        if data.get("erro"):
            return _capture(json.dumps({"error": "CEP não encontrado", "cep": cep_limpo}))

        return _capture(json.dumps({
            "cep": data.get("cep", ""),
            "logradouro": data.get("logradouro", ""),
            "complemento": data.get("complemento", ""),
            "bairro": data.get("bairro", ""),
            "cidade": data.get("localidade", ""),
            "estado": data.get("uf", ""),
            "ibge": data.get("ibge", ""),
        }, ensure_ascii=False))

    except (URLError, TimeoutError):
        logger.exception("tool_consultar_cep_error", cep=cep_limpo)
        return _capture(json.dumps({"error": "Falha ao consultar ViaCEP. Tente novamente.", "cep": cep_limpo}))


class ToolAgent:
    """Agent responsible for executing external actions and tool calls.

    Isolated from reasoning — only executes actions and returns raw results.
    """

    TOOLS = [lookup_data, execute_calculation, get_current_status, consultar_cep]

    def __init__(self) -> None:
        settings = get_settings()
        self._max_tokens = settings.agent_tokens.tool_agent_max_tokens
        self._model = create_bedrock_model(max_tokens=self._max_tokens)

        self._agent = Agent(
            model=self._model,
            system_prompt=TOOL_AGENT_SYSTEM_PROMPT,
            tools=self.TOOLS,
            callback_handler=None,
        )

    def execute(self, action_request: str) -> AgentResponse:
        """Execute a tool action based on the orchestrator's request."""
        global _last_tool_output  # noqa: PLW0603
        _last_tool_output = ""

        logger.info("tool_agent_start", request=action_request[:100])

        try:
            result = self._agent(action_request)
            content = str(result).strip()

            if not content and _last_tool_output:
                logger.info("tool_agent_using_captured_output")
                content = _last_tool_output

            if not content:
                content = '{"error": "Tool agent produced no output"}'

            logger.info("tool_agent_complete", response_len=len(content))
            return AgentResponse(
                content=content,
                agent_name="tool_agent",
                metadata={"action": action_request[:100]},
            )
        except Exception as exc:
            logger.exception("tool_agent_error")
            return AgentResponse(
                content=f"Tool execution failed: {exc}",
                agent_name="tool_agent",
                success=False,
            )

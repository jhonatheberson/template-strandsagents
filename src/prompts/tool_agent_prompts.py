"""Tool agent prompts — loaded from .md templates."""

from src.prompts.loader import load_prompt

TOOL_AGENT_SYSTEM_PROMPT = load_prompt("tool_agent_system")

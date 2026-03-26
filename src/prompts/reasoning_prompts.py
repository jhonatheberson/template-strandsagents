"""Reasoning agent prompts — loaded from .md templates."""

from src.prompts.loader import load_prompt

REASONING_SYSTEM_PROMPT = load_prompt("reasoning_system")


def build_reasoning_with_context_prompt(context: str, user_query: str) -> str:
    return load_prompt("reasoning_with_context", context=context, user_query=user_query)


def build_reasoning_without_context_prompt(user_query: str) -> str:
    return load_prompt("reasoning_without_context", user_query=user_query)


def build_fallback_prompt(user_query: str, fallback_reason: str) -> str:
    return load_prompt("reasoning_fallback", user_query=user_query, fallback_reason=fallback_reason)

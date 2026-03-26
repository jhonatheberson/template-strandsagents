"""Retriever agent prompts — loaded from .md templates."""

from src.prompts.loader import load_prompt

RETRIEVER_SYSTEM_PROMPT = load_prompt("retriever_system")


def build_query_transformation_prompt(user_query: str) -> str:
    return load_prompt("query_transformation", user_query=user_query)

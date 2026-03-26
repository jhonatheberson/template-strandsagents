"""Orchestrator agent prompts — loaded from .md templates."""

from src.prompts.loader import load_prompt

ORCHESTRATOR_SYSTEM_PROMPT = load_prompt("orchestrator_system")


def build_intent_classification_prompt(user_input: str) -> str:
    return load_prompt("intent_classification", user_input=user_input)

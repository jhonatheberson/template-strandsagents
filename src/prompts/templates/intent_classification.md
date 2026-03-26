---
name: intent_classification
version: "1.1"
agent: orchestrator
description: Classifies user intent to route to the correct agent pipeline.
variables:
  - user_input
---

# Task

Classify the user message into exactly one category.

# Categories

| Category | Description | Example |
|---|---|---|
| `rag_query` | Asks about specific information likely in a knowledge base (documents, policies, procedures, specs) | "What is the refund policy?" |
| `general_query` | General question, analysis request, creative/conversational response | "Explain the difference between REST and GraphQL" |
| `tool_action` | Wants to perform an action: data lookup, calculation, command execution | "Check the status of order ORD-123" |
| `clarification_needed` | Message is ambiguous, incomplete, or cannot be classified with confidence | "Do that thing" |

# User Message

{user_input}

# Response Format

Respond with ONLY a valid JSON object. No markdown, no explanation, no wrapping.

```json
{{
  "intent": "<category>",
  "confidence": <0.0-1.0>,
  "reasoning": "<one sentence explaining your classification>",
  "requires_rag": <true|false>,
  "requires_tool": "<tool_name or null>"
}}
```

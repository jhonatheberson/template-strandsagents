---
name: reasoning_without_context
version: "1.0"
agent: reasoning
description: Generates a response using only general knowledge (no RAG context).
variables:
  - user_query
---

# User Question

{user_query}

# Instructions

1. Provide a clear and accurate response using your general knowledge
2. Be honest about the limits of your knowledge — do not speculate or fabricate
3. Structure the response for readability (use lists, headings, bold when helpful)
4. If you're unsure, say so and suggest how the user might find a definitive answer

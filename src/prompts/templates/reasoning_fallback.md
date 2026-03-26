---
name: reasoning_fallback
version: "1.1"
agent: reasoning
description: Generates a best-effort response when RAG retrieval fails or returns irrelevant results.
variables:
  - user_query
  - fallback_reason
---

# Situation

The knowledge base search did not return relevant results for this question.

# Retrieval Status

{fallback_reason}

# User Question

{user_query}

# Instructions

1. Acknowledge briefly that the knowledge base did not have matching information
2. Provide the best possible answer using your general knowledge
3. If the question is clearly domain-specific and you cannot answer well, suggest:
   - Rephrasing the question with different keywords
   - Asking a more specific or broader version of the question
   - Checking if the relevant documents have been uploaded to the knowledge base
4. Be transparent — do not pretend the answer comes from the knowledge base

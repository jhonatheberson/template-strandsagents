---
name: query_transformation
version: "1.0"
agent: retriever
description: Transforms a user query into an optimized vector search query.
variables:
  - user_query
---

# Task

Transform the user query into an optimized search query for a vector knowledge base.

# Optimization Rules

- Remove conversational filler ("can you tell me", "I'd like to know", etc.)
- Keep key concepts, entities, and technical terms
- Expand obvious abbreviations (e.g. "ML" → "machine learning")
- Keep the language of the original query
- Be concise but preserve all important search terms

# Original Query

{user_query}

# Response

Return ONLY the optimized search query. No explanation, no quotes, no formatting.

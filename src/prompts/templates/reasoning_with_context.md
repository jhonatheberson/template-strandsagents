---
name: reasoning_with_context
version: "1.1"
agent: reasoning
description: Generates a response using retrieved context from the knowledge base.
variables:
  - context
  - user_query
---

# Retrieved Context

{context}

# User Question

{user_query}

# Instructions

1. Answer the question using ONLY the retrieved context above as your primary source
2. If the context fully answers the question, provide a complete response
3. If the context partially answers the question, answer what you can and clearly state what is missing
4. If the context is empty or irrelevant, state: "No relevant information was found in the knowledge base" and provide your best general answer
5. Reference specific documents or sections from the context when possible
6. Do not repeat the context verbatim — synthesize and rephrase

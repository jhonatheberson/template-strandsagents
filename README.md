<h1 align="center">
    <img alt="AWS Agent Core" title="#AWSAgentCore" src="./assets/home-mobile.png" />
</h1>

<h1 align="center">
   🤖 <a href="#"> AWS Agent Core </a>
</h1>

<h3 align="center">
    Multi-Agent System with Strands Agents, AWS Bedrock & RAG
</h3>

<p align="center">
  <img alt="GitHub language count" src="https://img.shields.io/github/languages/count/jhonatheberson/AWS-Agent-Core-Template?color=%2304D361">

  <img alt="Repository size" src="https://img.shields.io/github/repo-size/jhonatheberson/AWS-Agent-Core-Template">

  <a href="https://github.com/jhonatheberson/AWS-Agent-Core-Template/releases">
        <img alt="GitHub release" src="https://raster.shields.io/github/v/release/jhonatheberson/AWS-Agent-Core-Template.svg">
  </a>
  <a href="https://github.com/jhonatheberson/AWS-Agent-Core-Template/commits/master">
    <img alt="GitHub last commit" src="https://img.shields.io/github/last-commit/jhonatheberson/AWS-Agent-Core-Template">
  </a>

   <img alt="License" src="https://img.shields.io/badge/license-Apache--2.0-brightgreen">
   <a href="https://github.com/jhonatheberson/AWS-Agent-Core-Template/stargazers">
    <img alt="Stargazers" src="https://img.shields.io/github/stars/jhonatheberson/AWS-Agent-Core-Template?style=social">
  </a>

  <a href="https://github.com/jhonatheberson">
    <img alt="made by JhonatHeberson" src="https://img.shields.io/badge/made%20by-jhonatheberson-%237519C1">
  </a>
</p>

<h4 align="center">
  Status: development
</h4>

<p align="center">
 <a href="#about">About</a> •
 <a href="#architecture">Architecture</a> •
 <a href="#features">Features</a> •
 <a href="#how-it-works">How it works</a> •
 <a href="#tech-stack">Tech Stack</a> •
 <a href="#extending">Extending</a> •
 <a href="#how-to-contribute">How to contribute</a> •
 <a href="#author">Author</a> •
 <a href="#user-content-license">License</a>
</p>

---

## About

🤖 **AWS Agent Core** — A production-ready multi-agent system built with [Strands Agents](https://strandsagents.com), **AWS Bedrock**, and **Bedrock Knowledge Bases** (RAG). It implements an explicit orchestration pattern where a central coordinator routes user requests to specialized agents, each with a single responsibility.

---

## Architecture

```
┌──────────────────────────────────────────────────────────────────────┐
│                          User Input                                  │
└──────────────────────────┬───────────────────────────────────────────┘
                           │
                           ▼
┌──────────────────────────────────────────────────────────────────────┐
│                    ORCHESTRATOR AGENT                                 │
│                                                                      │
│  1. Classify intent (rag_query | general_query | tool_action)        │
│  2. Route to appropriate pipeline                                    │
│  3. Consolidate response                                             │
│                                                                      │
│  ┌─────────────┐   ┌─────────────┐   ┌─────────────┐               │
│  │ RAG Pipeline │   │General Pipe │   │ Tool Pipe   │               │
│  └──────┬──────┘   └──────┬──────┘   └──────┬──────┘               │
└─────────┼─────────────────┼─────────────────┼───────────────────────┘
          │                 │                 │
          ▼                 │                 ▼
┌──────────────────┐        │        ┌──────────────────┐
│ RETRIEVER AGENT  │        │        │   TOOL AGENT     │
│                  │        │        │                  │
│ • Query transform│        │        │ • lookup_data    │
│ • KB search      │        │        │ • consultar_cep  │
│ • Relevance eval │        │        │ • calculate      │
│ • Context build  │        │        │ • system_status  │
└────────┬─────────┘        │        └────────┬─────────┘
         │                  │                 │
         ▼                  ▼                 ▼
┌──────────────────────────────────────────────────────────────────────┐
│                     REASONING AGENT                                  │
│                                                                      │
│ • Receives context (from Retriever or Tool) or runs standalone       │
│ • Synthesizes final user-facing response                             │
│ • Handles fallback when RAG fails                                    │
└──────────────────────────────────────────────────────────────────────┘
                           │
                           ▼
                    Final Response
```

### Agent Responsibilities

| Agent | Responsibility | Accesses KB? | Generates Answer? |
|---|---|---|---|
| **Orchestrator** | Intent classification, routing, consolidation | No | No |
| **Retriever** | Query transformation, vector search, context assembly | **Yes (exclusive)** | No |
| **Reasoning** | Interpretation, synthesis, final response generation | No | **Yes** |
| **Tool Agent** | External action execution (APIs, calculations) | No | No |

### Orchestration Modes

1. **Deterministic** (default) — Intent is classified first, then a fixed pipeline executes. Fully predictable.
2. **LLM-routed** — The orchestrator LLM decides which agent-tools to call via Strands' native tool-calling. More flexible but less deterministic.

### Pipelines

**RAG Pipeline**

```
User → Orchestrator → [rag_query] → Retriever → Reasoning (with context) → Response
                                         ↓ (fallback if no results)
                                  Reasoning (fallback) → Response
```

**General Pipeline**

```
User → Orchestrator → [general_query] → Reasoning (no context) → Response
```

**Tool Pipeline**

```
User → Orchestrator → [tool_action] → Tool Agent → Reasoning (with result) → Response
```

---

## Features

- [x] Multi-agent architecture with explicit orchestration
- [x] RAG with AWS Bedrock Knowledge Bases (vector search)
- [x] Deterministic and LLM-routed orchestration modes
- [x] Prompt templates in Markdown with YAML front-matter, versioning, and caching
- [x] Context engineering with per-agent token budgets
- [x] Fallback strategy for RAG failures, low relevance, and agent errors
- [x] Built-in tools:
  - [x] `lookup_data` — query external data sources
  - [x] `execute_calculation` — safe math calculations
  - [x] `get_current_status` — system status checks
  - [x] `consultar_cep` — Brazilian address lookup via ViaCEP API
- [x] Structured JSON logging (structlog) — CloudWatch/Datadog ready
- [x] Request tracing with spans per agent
- [x] Configurable via `.env` with Pydantic settings validation
- [x] Interactive REPL and single-query CLI modes

---

## How it works

### Pre-requisites

Before you begin, you will need to have the following tools installed on your machine:

- [Python 3.11+](https://www.python.org/)
- [uv](https://docs.astral.sh/uv/) (recommended) or pip
- [AWS CLI](https://aws.amazon.com/cli/) configured (`aws configure`)
- Claude model access enabled in [Amazon Bedrock console](https://console.aws.amazon.com/bedrock/)
- (Optional) A [Bedrock Knowledge Base](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html) for RAG features

#### Installation

```bash
# Clone this repository
$ git clone https://github.com/jhonatheberson/AWS-Agent-Core-Template.git

# Access the project folder
$ cd AWS-Agent-Core-Template

# Install dependencies with uv
$ uv sync

# Or with pip
$ pip install -e .
```

#### Configuration

```bash
# Copy the environment template
$ cp .env.example .env
```

Edit `.env` with your settings:

```env
# Required
AWS_REGION=us-east-1
AWS_PROFILE=default
BEDROCK_MODEL_ID=us.anthropic.claude-sonnet-4-20250514-v1:0

# For RAG (get the ID from Bedrock Knowledge Base console)
KNOWLEDGE_BASE_ID=your-knowledge-base-id

# Relevance tuning
RAG_MIN_RELEVANCE_SCORE=0.2
RAG_RELEVANCE_THRESHOLD=0.3
```

#### Running the application

```bash
# Interactive mode (deterministic routing)
$ uv run python main.py

# Interactive mode (LLM-routed orchestration)
$ uv run python main.py --mode llm

# Single query
$ uv run python main.py --query "Qual o endereço do CEP 01001-000?"

# With tracing output
$ uv run python main.py --trace

# With console-friendly logs
$ uv run python main.py --log-format console
```

### Usage Examples

**RAG Query (Knowledge Base)**

```
You: What is the company's vacation policy?
  → Orchestrator classifies: rag_query (confidence: 0.92)
  → Retriever searches KB → finds 3 relevant documents
  → Reasoning synthesizes answer from documents
Assistant: Based on the company policy documents, employees are entitled to...
```

**Tool Action (CEP Lookup)**

```
You: Qual o endereço do CEP 01001-000?
  → Orchestrator classifies: tool_action (confidence: 0.95)
  → Tool Agent executes consultar_cep(cep="01001-000")
  → Reasoning formats the result
Assistant: O CEP 01001-000 corresponde a: Praça da Sé, lado ímpar — Sé, São Paulo/SP
```

**General Query**

```
You: Explain the difference between REST and GraphQL
  → Orchestrator classifies: general_query (confidence: 0.95)
  → Reasoning generates response directly
Assistant: REST and GraphQL are two different approaches to API design...
```

**Fallback (RAG failure)**

```
You: What is the quantum computing roadmap?
  → Orchestrator classifies: rag_query (confidence: 0.7)
  → Retriever searches KB → no relevant documents found
  → Fallback triggered → Reasoning generates best-effort response
Assistant: I wasn't able to find relevant information in the knowledge base...
```

---

## Tech Stack

The following tools were used in the construction of the project:

**Core**

- **[Strands Agents](https://strandsagents.com)** — Multi-agent framework with tool-calling support
- **[AWS Bedrock](https://aws.amazon.com/bedrock/)** — LLM provider (Claude, Nova)
- **[Bedrock Knowledge Bases](https://docs.aws.amazon.com/bedrock/latest/userguide/knowledge-base.html)** — RAG with vector search
- **[Python 3.11+](https://www.python.org/)** — Runtime
- **[uv](https://docs.astral.sh/uv/)** — Fast dependency manager

**Libraries**

- **[boto3](https://boto3.amazonaws.com/v1/documentation/api/latest/index.html)** — AWS SDK
- **[Pydantic](https://docs.pydantic.dev/)** + **[pydantic-settings](https://docs.pydantic.dev/latest/concepts/pydantic_settings/)** — Settings validation
- **[structlog](https://www.structlog.org/)** — Structured JSON logging
- **[python-dotenv](https://github.com/theskumar/python-dotenv)** — Environment configuration

> See the file [pyproject.toml](./pyproject.toml)

### Project Structure

```
├── main.py                                # Entry point (REPL + CLI)
├── pyproject.toml                         # Dependencies (uv/pip)
├── .env.example                           # Environment template
│
├── src/
│   ├── agents/
│   │   ├── orchestrator.py                # Central coordinator + intent routing
│   │   ├── retriever.py                   # RAG-only agent (KB search)
│   │   ├── reasoning.py                   # Response synthesis agent
│   │   └── tool_agent.py                  # External action executor
│   │
│   ├── services/
│   │   ├── bedrock_client.py              # Reusable Bedrock model factory
│   │   ├── rag_service.py                 # Bedrock Knowledge Bases integration
│   │   └── tracing.py                     # Lightweight observability spans
│   │
│   ├── config/
│   │   ├── settings.py                    # Pydantic settings from .env
│   │   └── logging.py                     # Structured logging (structlog)
│   │
│   ├── models/
│   │   └── schemas.py                     # Pydantic domain models
│   │
│   └── prompts/
│       ├── loader.py                      # .md template loader with cache
│       ├── orchestrator_prompts.py        # Orchestrator prompt wrappers
│       ├── retriever_prompts.py           # Retriever prompt wrappers
│       ├── reasoning_prompts.py           # Reasoning prompt wrappers
│       ├── tool_agent_prompts.py          # Tool agent prompt wrappers
│       └── templates/                     # Markdown prompt templates
│           ├── orchestrator_system.md
│           ├── intent_classification.md
│           ├── retriever_system.md
│           ├── query_transformation.md
│           ├── reasoning_system.md
│           ├── reasoning_with_context.md
│           ├── reasoning_without_context.md
│           ├── reasoning_fallback.md
│           └── tool_agent_system.md
```

### Observability

Built-in tracing tracks each request through the pipeline:

```json
{
  "trace_id": "0dfceecdde974afc",
  "total_spans": 3,
  "total_duration_ms": 7995.72,
  "spans": [
    {"name": "classify_intent", "duration_ms": 2024.06, "status": "ok"},
    {"name": "tool_agent", "duration_ms": 2750.16, "status": "ok"},
    {"name": "reasoning_agent", "duration_ms": 3221.50, "status": "ok"}
  ]
}
```

Structured JSON logs via `structlog` are production-ready for ingestion into CloudWatch, Datadog, or ELK.

### Fallback Strategy

| Scenario | Action |
|---|---|
| RAG retrieval returns no results | Reasoning agent generates best-effort response with disclaimer |
| Retrieved documents below relevance threshold | Same as above — fallback prompt used |
| Agent timeout | Controlled error message returned |
| Intent classification fails | Defaults to `general_query` with reduced confidence |
| Tool execution fails | Error details returned to user |

### Context Engineering

Each agent operates within token budgets to prevent context overflow:

| Agent | Max Tokens | Purpose |
|---|---|---|
| **Orchestrator** | 2048 | Lightweight classification and routing |
| **Retriever** | 2048 | Search queries and result evaluation |
| **Reasoning** | 4096 | Full response generation |
| **Tool Agent** | 1024 | Minimal tool execution |

Retrieved documents are truncated to 8000 characters before being passed to the Reasoning agent. Only documents above the minimum relevance score are included.

---

## Extending

This section explains how to extend each layer of the system: **Tools**, **Agents**, and **RAG Knowledge Bases**.

### 1. Adding a new Tool

Tools are Python functions that the Tool Agent can call. The LLM decides which tool to use based on its **docstring**.

**Files to change:** `src/agents/tool_agent.py`, `src/prompts/templates/tool_agent_system.md`

**Step 1** — Create the tool function with `@tool` decorator:

```python
# src/agents/tool_agent.py

@tool
def consultar_cnpj(cnpj: str) -> str:
    """Look up a Brazilian company by CNPJ number using the ReceitaWS API.

    Args:
        cnpj: The CNPJ number (14 digits). Accepts '00.000.000/0000-00' or '00000000000000'.

    Returns:
        JSON string with company name, address, status, and activity.
    """
    cnpj_limpo = cnpj.replace(".", "").replace("/", "").replace("-", "").replace(" ", "")
    logger.info("tool_consultar_cnpj", cnpj=cnpj_limpo)

    if not cnpj_limpo.isdigit() or len(cnpj_limpo) != 14:
        return _capture(json.dumps({"error": "CNPJ inválido", "cnpj": cnpj}))

    try:
        url = f"https://receitaws.com.br/v1/cnpj/{cnpj_limpo}"
        with urlopen(url, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        return _capture(json.dumps({
            "cnpj": data.get("cnpj", ""),
            "razao_social": data.get("nome", ""),
            "fantasia": data.get("fantasia", ""),
            "situacao": data.get("situacao", ""),
            "atividade_principal": data.get("atividade_principal", [{}])[0].get("text", ""),
            "municipio": data.get("municipio", ""),
            "uf": data.get("uf", ""),
        }, ensure_ascii=False))
    except Exception:
        return _capture(json.dumps({"error": "Falha ao consultar CNPJ", "cnpj": cnpj_limpo}))
```

> **Important:** Always wrap the return with `_capture()` — this guarantees the output is captured even if the LLM doesn't relay it.

**Step 2** — Register the tool in the `TOOLS` list:

```python
# src/agents/tool_agent.py

class ToolAgent:
    TOOLS = [lookup_data, execute_calculation, get_current_status, consultar_cep, consultar_cnpj]
```

**Step 3** — Update the tool agent prompt to document the new tool:

```markdown
<!-- src/prompts/templates/tool_agent_system.md — add a row to the table -->

| `consultar_cnpj` | Look up Brazilian company info by CNPJ | cnpj="00.000.000/0000-00" |
```

**Step 4** — Test it:

```bash
uv run python main.py --query "Consulta o CNPJ 00.000.000/0001-91"
```

#### Tool design checklist

| Rule | Why |
|---|---|
| **Descriptive docstring** | The LLM reads it to decide when to call the tool |
| **Type hints on all params** | Strands auto-generates JSON Schema from them |
| **`Args:` section in docstring** | Each param needs a description for the LLM |
| **Return `str` (JSON)** | Always return a serialized string for the LLM to process |
| **Wrap return with `_capture()`** | Safety net if the LLM doesn't output the result |
| **Handle errors gracefully** | Return error JSON, never raise exceptions |

---

### 2. Adding a new Agent

Agents are specialized workers with their own system prompt, model config, and tools. Every agent connects to the Orchestrator — never to other agents directly.

**Files to create/change:**

| File | Action |
|---|---|
| `src/agents/my_agent.py` | Create — the agent class |
| `src/prompts/templates/my_agent_system.md` | Create — the system prompt |
| `src/prompts/my_agent_prompts.py` | Create — prompt loader wrapper |
| `src/agents/orchestrator.py` | Edit — register the agent |
| `src/models/schemas.py` | Edit — add intent type (if needed) |
| `src/prompts/templates/intent_classification.md` | Edit — add category (if needed) |
| `src/prompts/templates/orchestrator_system.md` | Edit — document the agent |

**Step 1** — Create the agent class:

```python
# src/agents/my_agent.py

from __future__ import annotations

from strands import Agent

from src.config.logging import get_logger
from src.models.schemas import AgentResponse
from src.prompts.loader import load_prompt
from src.services.bedrock_client import create_bedrock_model

logger = get_logger(__name__)


class SummaryAgent:
    """Agent specialized in summarizing long texts."""

    def __init__(self) -> None:
        self._model = create_bedrock_model(max_tokens=2048)
        self._agent = Agent(
            model=self._model,
            system_prompt=load_prompt("summary_agent_system"),
            tools=[],
            callback_handler=None,
        )

    def summarize(self, text: str, style: str = "concise") -> AgentResponse:
        logger.info("summary_agent_start", text_len=len(text), style=style)

        prompt = f"Summarize the following text in a {style} style:\n\n{text}"

        try:
            result = self._agent(prompt)
            content = str(result)
            return AgentResponse(content=content, agent_name="summary_agent")
        except Exception as exc:
            logger.exception("summary_agent_error")
            return AgentResponse(
                content=f"Summarization failed: {exc}",
                agent_name="summary_agent",
                success=False,
            )
```

**Step 2** — Create the system prompt:

```markdown
<!-- src/prompts/templates/summary_agent_system.md -->
---
name: summary_agent_system
version: "1.0"
agent: summary_agent
description: Specialized agent for text summarization.
---

# Role

You are a text summarization specialist.
Your job is to produce clear, accurate summaries of the provided text.

# Rules

- Preserve all key facts and figures
- Do not add information that is not in the original text
- Respect the requested style (concise, detailed, bullet points)
- If the text is too short to summarize, return it as-is with a note
```

**Step 3** — Create the prompt wrapper:

```python
# src/prompts/my_agent_prompts.py

from src.prompts.loader import load_prompt

SUMMARY_AGENT_SYSTEM_PROMPT = load_prompt("summary_agent_system")
```

**Step 4** — Register in the Orchestrator:

```python
# src/agents/orchestrator.py

from src.agents.my_agent import SummaryAgent

class OrchestratorAgent:
    def __init__(self) -> None:
        # ... existing agents ...
        self._summary_agent = SummaryAgent()

        # Add a @tool wrapper for LLM-routed mode:
        @tool
        def summary_agent(text: str) -> str:
            """Summarize a long text into a concise version.

            Use this when the user asks to summarize, condense, or shorten a text.

            Args:
                text: The text to summarize.

            Returns:
                A concise summary.
            """
            response = self._summary_agent.summarize(text)
            return response.content

        # Add to the orchestrator's tool list:
        self._orchestrator = Agent(
            tools=[retriever_agent, reasoning_agent, tool_agent, summary_agent],
            ...
        )
```

**Step 5** — (Optional) Add a new intent type for deterministic routing:

```python
# src/models/schemas.py

class IntentType(StrEnum):
    RAG_QUERY = "rag_query"
    GENERAL_QUERY = "general_query"
    TOOL_ACTION = "tool_action"
    SUMMARIZATION = "summarization"            # ← new
    CLARIFICATION_NEEDED = "clarification_needed"
```

```python
# src/agents/orchestrator.py — _route_deterministic()

if intent.intent == IntentType.SUMMARIZATION:
    with tracer.span("summary_agent"):
        return self._summary_agent.summarize(user_input)
```

**Step 6** — Update the orchestrator and classification prompts:

```markdown
<!-- src/prompts/templates/orchestrator_system.md — add to the table -->

| `summary_agent` | User asks to summarize, condense, or shorten a text |
```

```markdown
<!-- src/prompts/templates/intent_classification.md — add to the categories table -->

| `summarization` | Asks to summarize, condense, or create a shorter version of a text | "Summarize this article for me" |
```

#### Agent design flow

```
1. src/agents/my_agent.py              → Agent class with single responsibility
2. src/prompts/templates/my_agent.md   → System prompt in Markdown
3. src/prompts/my_agent_prompts.py     → Thin loader wrapper
4. src/agents/orchestrator.py          → @tool wrapper + registration
5. src/models/schemas.py               → New IntentType (optional)
6. src/prompts/templates/intent_*.md   → Update classification categories
7. src/prompts/templates/orch_*.md     → Document the new agent
```

---

### 3. Configuring RAG with a Knowledge Base

The RAG pipeline uses **AWS Bedrock Knowledge Bases** for vector search. Only the `RetrieverAgent` accesses the Knowledge Base — this is enforced by architecture.

```
S3 Bucket (documents) → Bedrock KB (embedding + indexing) → RetrieverAgent (search) → ReasoningAgent (answer)
```

#### 3.1 Creating a Knowledge Base in AWS

1. Open the [Amazon Bedrock console](https://console.aws.amazon.com/bedrock/) → **Knowledge bases** → **Create**

2. Configure:

| Setting | Recommended Value | Notes |
|---|---|---|
| **Embedding model** | `cohere.embed-multilingual-v3` | Best for Portuguese/multilingual. Alternative: `amazon.titan-embed-text-v2:0` |
| **Vector store** | Default (OpenSearch Serverless) | Managed by AWS, no setup needed |
| **Chunking strategy** | Fixed size, 300–500 tokens | Smaller chunks = higher relevance scores |
| **Overlap** | 20% | Prevents context being split mid-sentence |

1. Add a **data source** (S3 bucket) and upload your documents (PDF, TXT, MD, HTML, CSV, DOC)

2. Click **Sync** to index the documents

#### 3.2 Connecting the Knowledge Base to the project

**Step 1** — Copy the Knowledge Base ID from the console and set it in `.env`:

```env
KNOWLEDGE_BASE_ID=FZABUHL9SF
```

**Step 2** — Verify the connection works:

```bash
uv run python -c "
from dotenv import load_dotenv; load_dotenv()
from src.services.bedrock_client import get_bedrock_runtime_client
from src.config.settings import get_settings
s = get_settings(); c = get_bedrock_runtime_client()
r = c.retrieve(
    knowledgeBaseId=s.rag.knowledge_base_id,
    retrievalQuery={'text': 'your test query here'},
    retrievalConfiguration={'vectorSearchConfiguration': {'numberOfResults': 5}}
)
for doc in r['retrievalResults']:
    print(f'  score={doc[\"score\"]:.4f}  {doc[\"content\"].get(\"text\", \"\")[:80]}...')
"
```

**Step 3** — Tune the relevance thresholds based on the scores you see:

```env
# Set MIN to ~0.05 below your lowest acceptable score
RAG_MIN_RELEVANCE_SCORE=0.2

# Set THRESHOLD to the average you consider "good enough"
RAG_RELEVANCE_THRESHOLD=0.3
```

| Your scores range | `RAG_MIN_RELEVANCE_SCORE` | `RAG_RELEVANCE_THRESHOLD` |
|---|---|---|
| 0.60 – 0.85 (high quality) | 0.50 | 0.60 |
| 0.35 – 0.50 (medium) | 0.25 | 0.35 |
| 0.20 – 0.40 (low, few docs) | 0.15 | 0.25 |

#### 3.3 Improving RAG quality

| Technique | How | Impact |
|---|---|---|
| **Better documents** | Use Markdown/TXT instead of scanned PDFs | Eliminates garbled chunks |
| **Smaller chunks** | Reduce chunk size to 300 tokens | Higher relevance scores |
| **Multilingual embedding** | Use `cohere.embed-multilingual-v3` | Better for pt-BR queries |
| **More documents** | Add related content to S3 and re-sync | Broader coverage |
| **Query transformation** | Already built-in via RetrieverAgent | Optimizes search queries |

#### 3.4 Using multiple Knowledge Bases

To route different topics to different KBs, create a second `RetrieverAgent` instance:

```python
# src/agents/orchestrator.py

class OrchestratorAgent:
    def __init__(self) -> None:
        self._retriever_hr = RetrieverAgent()           # default KB from .env
        self._retriever_legal = RetrieverAgent()         # override KB

        # Override the KB ID for the second retriever:
        self._retriever_legal._rag_service._kb_id = "LEGAL_KB_ID_HERE"
```

Or better — make the KB ID configurable per retriever:

```python
# src/agents/retriever.py — modify __init__ to accept kb_id

class RetrieverAgent:
    def __init__(self, knowledge_base_id: str | None = None) -> None:
        self._rag_service = RAGService(knowledge_base_id=knowledge_base_id)
        ...
```

```python
# src/agents/orchestrator.py

self._retriever_hr = RetrieverAgent()                              # uses KNOWLEDGE_BASE_ID from .env
self._retriever_legal = RetrieverAgent(knowledge_base_id="XXXXX")  # uses a different KB
```

Then create separate `@tool` wrappers for each:

```python
@tool
def retriever_hr(query: str) -> str:
    """Search HR policies, benefits, and employee handbook."""
    ...

@tool
def retriever_legal(query: str) -> str:
    """Search legal contracts, compliance documents, and regulations."""
    ...
```

---

## How to contribute

1. Fork the project.
2. Create a new branch with your changes: `git checkout -b my-feature`
3. Save your changes and create a commit message telling what you did: `git commit -m "feature: My new feature"`
4. Submit your changes: `git push origin my-feature`

> If you have any questions check this [guide on how to contribute](./CONTRIBUTING.md)

---

## Author

<a href="https://github.com/jhonatheberson">
 <img style="border-radius: 50%;" src="https://avatars3.githubusercontent.com/u/42505240?s=460&u=20d12ba68e5b22a99167d26cb85d28815599d08c&v=4" width="100px;" alt="Jhonat Heberson"/>
 <br />
 <sub><b>Jhonat Heberson</b></sub></a> <a href="https://github.com/jhonatheberson" title="Github"></a>
 <br />

[![Linkedin Badge](https://img.shields.io/badge/-Jhonat-blue?style=flat-square&logo=Linkedin&logoColor=white&link=https://www.linkedin.com/in/jhonat-heberson-64816616a/)](https://www.linkedin.com/in/jhonat-heberson-64816616a/)
[![Gmail Badge](https://img.shields.io/badge/-jhonatheberson@gmail.com-c14438?style=flat-square&logo=Gmail&logoColor=white&link=mailto:jhonatheberson@gmail.com)](mailto:jhonatheberson@gmail.com)

---

## License

This project is under the license [Apache-2.0](./LICENSE).

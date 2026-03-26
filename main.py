"""AWS Agent Core — Multi-Agent System with StrandsAgents + Bedrock + RAG.

Entry point supporting both interactive REPL and single-query modes.
"""

from __future__ import annotations

import argparse
import sys

from dotenv import load_dotenv

from src.agents.orchestrator import OrchestratorAgent
from src.config.logging import get_logger, setup_logging
from src.config.settings import get_settings


def run_interactive(orchestrator: OrchestratorAgent, use_llm_routing: bool = False) -> None:
    """Run the interactive REPL loop."""
    logger = get_logger("main")

    print("\n╔══════════════════════════════════════════════════════════╗")
    print("║         AWS Agent Core — Multi-Agent System             ║")
    print("║  Type your question or 'quit' to exit                   ║")
    print("║  Commands: /trace, /mode [deterministic|llm]            ║")
    print("╚══════════════════════════════════════════════════════════╝\n")

    while True:
        try:
            user_input = input("You: ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nGoodbye!")
            break

        if not user_input:
            continue

        if user_input.lower() in ("quit", "exit", "/quit", "/exit"):
            print("Goodbye!")
            break

        if user_input.startswith("/mode"):
            parts = user_input.split()
            if len(parts) > 1 and parts[1] == "llm":
                use_llm_routing = True
                print("[Mode switched to LLM-routed orchestration]")
            else:
                use_llm_routing = False
                print("[Mode switched to deterministic orchestration]")
            continue

        logger.info("user_input_received", input=user_input[:200])

        try:
            if use_llm_routing:
                response = orchestrator.process_with_orchestrator_agent(user_input)
            else:
                response = orchestrator.process(user_input)

            print(f"\nAssistant: {response.content}\n")

            if user_input.startswith("/trace") or "--trace" in sys.argv:
                trace = response.metadata.get("trace", {})
                if trace:
                    print(f"  [Trace: {trace.get('trace_id', 'N/A')} | "
                          f"Spans: {trace.get('total_spans', 0)} | "
                          f"Duration: {trace.get('total_duration_ms', 0):.1f}ms]")
                    for span in trace.get("spans", []):
                        print(f"    → {span['name']}: {span['duration_ms']:.1f}ms [{span['status']}]")
                    print()

        except Exception:
            logger.exception("request_processing_error")
            print("\nAssistant: Sorry, an error occurred while processing your request.\n")


def run_single_query(orchestrator: OrchestratorAgent, query: str, use_llm_routing: bool = False) -> None:
    """Process a single query and exit."""
    logger = get_logger("main")
    logger.info("single_query", query=query[:200])

    response = (
        orchestrator.process_with_orchestrator_agent(query)
        if use_llm_routing
        else orchestrator.process(query)
    )

    print(response.content)

    if "--trace" in sys.argv:
        trace = response.metadata.get("trace", {})
        if trace:
            print(f"\n--- Trace: {trace.get('trace_id', 'N/A')} ---")
            for span in trace.get("spans", []):
                print(f"  {span['name']}: {span['duration_ms']:.1f}ms [{span['status']}]")


def main() -> None:
    parser = argparse.ArgumentParser(description="AWS Agent Core — Multi-Agent System")
    parser.add_argument("--query", "-q", type=str, help="Single query to process (non-interactive)")
    parser.add_argument("--mode", choices=["deterministic", "llm"], default="deterministic",
                        help="Orchestration mode: deterministic (default) or llm-routed")
    parser.add_argument("--trace", action="store_true", help="Show tracing information")
    parser.add_argument("--log-format", choices=["json", "console"], default="console",
                        help="Log output format")
    args = parser.parse_args()

    load_dotenv()
    settings = get_settings()
    setup_logging(level=settings.logging.log_level, fmt=args.log_format)

    logger = get_logger("main")
    logger.info(
        "system_startup",
        model=settings.bedrock.model_id,
        region=settings.aws.region,
        kb_configured=bool(settings.rag.knowledge_base_id),
        mode=args.mode,
    )

    orchestrator = OrchestratorAgent()
    use_llm = args.mode == "llm"

    if args.query:
        run_single_query(orchestrator, args.query, use_llm_routing=use_llm)
    else:
        run_interactive(orchestrator, use_llm_routing=use_llm)


if __name__ == "__main__":
    main()

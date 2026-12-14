"""CLI demo for Prototype 001: one question -> Master -> Critic -> revise.

Run from backend/:
  python -m app.cli "What is the capital of Australia?" --provider mock
  python -m app.cli "What is the capital of Australia?" --provider live

--provider mock (default) uses clearly-labelled FAKE offline test
providers. --provider live uses Provider A/B from env (Meta AI if so
configured) and fails cleanly when they are not configured.
"""
import argparse
import json
import sys
import uuid

from app.config import Settings
from app.orchestrator import Orchestrator
from app.providers import ProviderNotConfiguredError, get_providers


def main(argv=None):
    parser = argparse.ArgumentParser(description="AI Nexus Prototype 001 CLI")
    parser.add_argument("question", help="one question to run through Master -> Critic -> revision")
    parser.add_argument("--provider", choices=["mock", "live"], default="mock")
    parser.add_argument("--json", action="store_true", help="print machine-readable JSON")
    args = parser.parse_args(argv)

    settings = Settings.from_env()
    master, critic = get_providers(settings, use_mock=(args.provider == "mock"))
    result = Orchestrator(master=master, critic=critic, settings=settings).run(
        str(uuid.uuid4()), args.question)

    payload = {
        "provider_mode": args.provider,
        "state": result.state,
        "path": result.path,
        "model_calls": result.model_calls,
        "final_text": result.final_text,
        "disagreement_note": result.disagreement_note,
        "error": result.error,
    }
    if args.json:
        print(json.dumps(payload, indent=2))
    else:
        label = "MOCK (fake offline providers, not Meta AI)" if args.provider == "mock" else "LIVE providers from env"
        print(f"Provider mode: {label}")
        print(f"State: {result.state}  Path: {result.path}  Model calls: {result.model_calls}")
        if result.disagreement_note:
            print(f"Note: {result.disagreement_note}")
        if result.error:
            print(f"Error: {result.error}")
        if result.final_text:
            print("\nFinal answer:\n" + result.final_text)
    return 0 if result.state == "COMPLETED" else 2


if __name__ == "__main__":
    try:
        sys.exit(main())
    except ProviderNotConfiguredError as exc:
        print(f"Not configured: {exc}", file=sys.stderr)
        sys.exit(2)

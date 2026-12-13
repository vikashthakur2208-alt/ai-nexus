# Experiment A: Master only.
# Experiment B: Master + Critic + revision (same prompts/settings).
"""Evaluation runner skeleton.

This does NOT fabricate results and makes no real provider calls.
Providers A/B are not chosen yet and no keys are in the repo. Once
providers are configured securely via environment variables
(see .env.example), wire the official APIs in backend/app/providers.py,
then run both conditions, score blind using rubric.md, and only then
fill in results. Until then this script reports that the experiment
has not been run.
"""
import json
import os
import pathlib
import sys

ROOT = pathlib.Path(__file__).parent
QUESTIONS_PATH = ROOT / "questions.json"


def load_questions(path=QUESTIONS_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def main():
    questions = load_questions()
    if len(questions) != 40:
        print(f"Frozen set must contain exactly 40 questions, found {len(questions)}")
        return 2
    missing = [name for name in ("PROVIDER_A_API_KEY", "PROVIDER_B_API_KEY",
                                  "PROVIDER_A_MODEL", "PROVIDER_B_MODEL")
               if not os.environ.get(name, "").strip()]
    if missing:
        print("Experiment not run: Provider A/B not configured. Missing env vars: "
              + ", ".join(missing))
        print("No results fabricated. Set keys securely as environment variables,")
        print("never in code or the repo, then wire providers.py first.")
        return 2
    print("Providers are configured in env, but backend/app/providers.py is not")
    print("wired to a chosen official API yet. No results fabricated; wire the")
    print("providers first, then run Experiment A and Experiment B.")
    return 2


if __name__ == "__main__":
    sys.exit(main())

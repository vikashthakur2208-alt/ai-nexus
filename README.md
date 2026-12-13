# AI Nexus: Multi-Model Chat Assistant

A proposal-stage project: one Android chat screen backed by a Master model draft and a Critic model review. The Master revises only when the Critic finds a real issue, and the evaluation measures whether that Critic step actually improves answers - reported either way.

Full proposal (v2, unchanged): [docs/proposal_v2.md](docs/proposal_v2.md)

## Status (honest)

- Proposal v2 is committed in docs/.
- Backend skeleton implements Prototype 001 in code: one question, Master draft -> Critic review -> at most one revision, with structured Critic JSON validation and failure paths.
- No real provider calls have been made from this repo yet. Provider A and Provider B have not been chosen, and no API keys are in this repo. Keys, if used later, must be supplied securely as environment variables (see .env.example for variable names only).
- No experiment results yet. evaluation/questions.json is a frozen 40-question pilot set (4 categories x 10). evaluation/run_experiments.py does not fabricate results; it reports that the run has not happened until providers are configured.
- Android is a placeholder only (android/README.md) for the Week 4 milestone in the proposal.
- This repo is for code and docs. It is not hosting/running the service; deployment is a later step.
- The repo is not pinned yet. Per the proposal milestones, pinning waits until the Week 6 evaluation report.

## Structure

- README.md, .gitignore (.env ignored; added before code), .env.example
- docs/proposal_v2.md
- backend/app/main.py - FastAPI POST /chat
- backend/app/orchestrator.py - Master -> Critic -> revision workflow
- backend/app/providers.py - Provider A / Provider B wrappers (not configured by default)
- backend/app/critic_schema.py - Critic JSON validation
- backend/app/config.py - limits, timeouts, model names from env
- backend/tests/ - JSON validation and failure-path tests (fake providers)
- backend/requirements.txt, backend/Dockerfile
- evaluation/questions.json - frozen 40-question pilot set
- evaluation/rubric.md - scoring rubric from the proposal
- evaluation/run_experiments.py - Experiment A (Master only) and B (Master+Critic) - not run yet
- android/README.md - Week 4 placeholder only

## Run locally (skeleton, no providers configured)

cd backend
pip install -r requirements.txt
python -m pytest tests -q
uvicorn app.main:app --reload

POST /chat with no providers configured returns a clean FAILED state instead of a partial answer. Tests use fake providers only and make no real provider calls.

## Evaluation

See evaluation/rubric.md. Experiment A is Master-only; Experiment B is Master + Critic + revision, on the same frozen questions and settings, with blind scoring. A 40-question pilot is preliminary, not proof of broad reliability - see the proposal, section 12.

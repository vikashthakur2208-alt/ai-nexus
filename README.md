# AI Nexus: Master draft -> Critic review -> one revision

One Android-ready chat backend where a **Master** model drafts an answer, a
**Critic** model reviews it with structured JSON, and the Master revises
**at most once** -- only when the Critic finds a real issue. The evaluation
measures whether that Critic step actually helps, and reports either way.

Full proposal (v2, unchanged): [docs/proposal_v2.md](docs/proposal_v2.md)

## Status (honest, 14 Dec 2026)

- **Prototype 001 is complete and runnable offline.** Master -> Critic ->
  at most one revision, hard cap of 3 model calls per request, structured
  Critic JSON validation with retry-then-fallback failure paths.
- **28 tests pass** (`uv run pytest -q`): Critic schema validation, failure
  paths (invalid JSON, timeouts, failing Master), providers, API endpoint,
  and the evaluation runner.
- **Evaluation mock run committed**: [evaluation/results_summary.md](evaluation/results_summary.md)
  -- 40/40 questions completed in Experiment B (33 master-only, 7 revised,
  87 model calls) using **FAKE offline mock providers**. This proves the
  orchestration plumbing only. It is **not** a Meta AI result and makes no
  accuracy claim. Blind human scoring per the rubric is still pending.
- **Meta AI**: per the owner's direction ("just use Meta AI"), Provider A/B
  are wired as OpenAI-compatible chat-completion clients -- configure them
  as Meta AI (e.g. the Llama API) via env vars, see Configuration below.
  On 14 Dec 2026 the Meta AI web chat was also tried directly (prompt box
  usable, but Send triggered a birthday/login gate, so no response was
  obtained) -- full record: [evaluation/meta_ai_browser_test.md](evaluation/meta_ai_browser_test.md).
  **No real provider calls have been made from this completion run**, and
  no API keys are in this repo.
- Android is still a placeholder ([android/README.md](android/README.md),
  the Week 4 milestone in the proposal). This repo is code + docs; it is
  not a hosted service.

## How it works

```mermaid
flowchart LR
    Q["Question"] --> M["Master: draft answer"]
    M --> C{"Critic: structured JSON review"}
    C -->|"accept / uncertain"| F["Final answer (Master draft)"]
    C -->|"revise"| R["Master: one revision"]
    R --> F
    C -.->|"invalid JSON / timeout, retried once"| F
    M -.->|"draft fails"| E["FAILED, no partial answer"]
```

Workflow states, the 3-call cap, and failure handling follow proposal
sections 4.1-4.3 and 6. The Critic must return
`{verdict, issues[], recommendations[]}`; `backend/app/critic_schema.py`
rejects invalid JSON and schema violations (e.g. `accept` with issues,
`revise` without recommendations, high-severity factual errors without
evidence).

## Quickstart (offline, no keys needed)

```bash
uv run pytest -q                                    # 28 tests pass
uv run python evaluation/run_experiments.py --mode mock   # plumbing summary
cd backend
uv run python -m app.cli "What is the capital of Australia, and which city is its largest?" --provider mock
uv run uvicorn app.main:app --reload   # needs USE_MOCK_PROVIDERS=1 for local mock demo, see below
```

The CLI `--provider mock` mode uses FAKE rule-based test providers --
clearly labelled in the output. They are not Meta AI.

## Configuration (live Meta AI mode)

Variable names only -- set real values in your shell or a secret
manager, never in code, this repo, or chat:

| Variable | Meaning |
|---|---|
| `PROVIDER_A_API_KEY` / `PROVIDER_A_MODEL` / `PROVIDER_A_BASE_URL` | Provider A (Master). For Meta AI/Llama API use base URL `https://api.llama.com/v1` and your model name. |
| `PROVIDER_B_API_KEY` / `PROVIDER_B_MODEL` / `PROVIDER_B_BASE_URL` | Provider B (Critic); may be the same Meta endpoint or another OpenAI-compatible one. |
| `USE_MOCK_PROVIDERS=1` | Local demo/tests only: FAKE offline mock providers, no network. Not for reporting results. |
| `REQUEST_TIMEOUT_SECONDS`, `MAX_MODEL_CALLS_PER_REQUEST`, `DAILY_REQUEST_LIMIT_PER_USER`, `MONTHLY_SPEND_CAP_USD`, `MAX_TOKENS_PER_QUESTION` | Limits from the proposal. |

`.env` is git-ignored (added before any code) and `.env.example` lists
names only. With no providers configured, `POST /chat` returns a clean
`FAILED` state instead of a partial answer, and
`python evaluation/run_experiments.py --mode live` exits 2 without
fabricating results.

## API

- `GET /health` -> `{"status": "ok"}`
- `GET /providers` -> mode + configured flags + model names (never keys)
- `POST /chat` `{"question": "..."}` ->
  `{request_id, state, final_text, path, disagreement_note, model_calls, error}`
  where `path` is `master_only` or `revised`.

## Evaluation

See [evaluation/rubric.md](evaluation/rubric.md). Experiment A is Master
only; Experiment B is Master + Critic + revision, same frozen 40 questions
(4 categories x 10) and settings. `--mode mock` (default) regenerates the
committed plumbing summary with fake providers; `--mode live` runs real
configured providers. Aggregates only are committed -- no raw provider
logs. A 40-question pilot is preliminary, not proof of broad reliability.

## Repo tree

```text
ai-nexus/
|-- README.md                  this file
|-- pyproject.toml / uv.lock   deps + pytest config (uv)
|-- .gitignore / .env.example  .env ignored before code; names only
|-- docs/proposal_v2.md        full proposal
|-- backend/
|   |-- app/
|   |   |-- main.py            FastAPI: POST /chat, GET /health, GET /providers
|   |   |-- orchestrator.py    Master -> Critic -> at most one revision
|   |   |-- critic_schema.py   structured Critic JSON validation
|   |   |-- providers.py       live A/B clients + clearly-labelled FAKE mocks
|   |   |-- config.py          env-only settings
|   |   `-- cli.py             python -m app.cli "..." --provider mock|live
|   |-- tests/                 schema, failure-path, provider, API, eval tests
|   |-- requirements.txt / Dockerfile
|-- evaluation/
|   |-- questions.json         frozen 40-question pilot set
|   |-- rubric.md              scoring rubric (blind human scoring pending)
|   |-- run_experiments.py     --mode mock|live
|   |-- results_summary.md/.json   committed mock-run aggregates
|   `-- meta_ai_browser_test.md    14 Dec 2026 Meta AI web attempt record
`-- android/README.md          Week 4 placeholder only (not built yet)
```

## Author

Vikash Kumar -- AI evaluation portfolio:
https://vikash-ai-evaluation-portfolio.lovable.app

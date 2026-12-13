# AI Nexus: Multi-Model Chat Assistant (Project Proposal v2)

**Author:** Vikash Kumar
**Status:** Proposal, version 2 (incorporates technical review)

## 1. Summary

AI Nexus is an Android chat app with one screen. The user talks to a single Master assistant. Behind the screen, a backend calls two AI models from different providers through their official APIs. The Master drafts an answer, a Critic reviews it against a structured checklist, and the Master revises only when the Critic finds a real issue. The user receives one answer, with a short note when the models disagreed.

The core claim is not that adding a second model makes answers better. The claim is measured: the project tests whether the Critic step improves answers, and reports the result either way.

## 2. Problem

Getting a second opinion on a question means copying it into several AI tools, comparing answers, and deciding which to trust. This is slow, and it offers no measure of whether the combined answer is more reliable.

## 3. Goals

- One conversation screen on Android.
- Official APIs only, with keys held on the backend.
- A Master + Critic workflow that is evaluated against a baseline.
- Predictable cost per question, with hard limits enforced in the application.
- A working MVP first, then a measured portfolio case study.

**Out of scope for v1:** driving consumer AI apps on the phone, screen reading, voice, image input, multi-user accounts, and research tools (Version 2 candidates).

## 4. Architecture

```
Android app (single chat screen)
        │  HTTPS
        ▼
FastAPI backend ── auth, conversation store (PostgreSQL), usage logging
        │
        ▼
Orchestration engine
   ├── Master model  (Provider A): drafts and revises
   └── Critic model  (Provider B): returns structured review
        │
        ▼
Final answer + disagreement note → Android
```

**v1 runs synchronously.** The backend handles one request by running the workflow to completion and returning the result. Redis and background workers are added only when persistent jobs are needed, which is likely after the first working prototype.

### 4.1 Workflow states

Each request moves through these states, which the backend stores and the app displays:

| State | Meaning |
|-------|---------|
| `RECEIVED` | Question accepted and validated |
| `MASTER_PROCESSING` | Master drafting the answer |
| `CRITIC_REVIEWING` | Critic checking the draft |
| `MASTER_REVISING` | Master revising, only if the Critic requested it |
| `COMPLETED` | Final answer returned |
| `FAILED` | Workflow stopped; fallback response returned |

### 4.2 Structured Critic output

The Critic must return JSON, validated by the backend before use:

```json
{
  "verdict": "accept | revise | uncertain",
  "issues": [
    {
      "type": "factual_error | unsupported_claim | missed_instruction | other",
      "description": "Specific statement that is wrong or unsupported",
      "severity": "low | medium | high",
      "evidence": "Reasoning for the objection, or null if none"
    }
  ],
  "recommendations": ["Concrete fix for each issue"]
}
```

Rules:
- Invalid JSON counts as a Critic failure, handled under section 4.3.
- `accept` with no issues ends the workflow.
- `uncertain` returns the Master draft with a note that the review was inconclusive.
- `revise` triggers one Master revision, using only the issues and recommendations, not the Critic's free text.

### 4.3 Failure handling

| Failure | Behavior |
|---------|----------|
| Provider request times out | Timeout per call (for example, 30 seconds), then one retry |
| Retries exhausted | Return the Master draft with a notice that review was unavailable |
| Master fails on the first draft | Return a clear error and a retry option; no partial answer |
| Invalid Critic JSON | Treat as `uncertain` after one retry |
| Network drop on the phone | Request is idempotent; the app can re-fetch the result by request ID |
| Duplicate submission | Reject a repeat of the same request ID while it is still processing |

The user never sees an indefinite loading screen. Every request ends in `COMPLETED` or `FAILED` within a fixed time budget.

### 4.4 Stack

| Component | Technology |
|-----------|------------|
| Android | Kotlin |
| Backend | Python, FastAPI |
| AI integration | Official provider APIs |
| Database | PostgreSQL |
| Deployment | Docker, cloud hosting |
| Notifications (later) | Firebase Cloud Messaging |

## 5. Model roles

| Role | Purpose | Provider |
|------|---------|----------|
| Master | Drafts and revises the answer | Provider A (one mid-tier model) |
| Critic | Finds errors, unsupported claims, and missed instructions | Provider B (different company from Master) |

Using different providers reduces the chance that both models share the same blind spot. It does not guarantee independence, so the evaluation still measures the outcome directly.

**Design rules for the Critic:**
- Identify specific errors instead of approving the answer in general terms.
- Require evidence for any high-severity factual objection.
- Never treat agreement between models as proof of correctness.

## 6. Cost and usage controls

Provider spending limits are not enough. The application enforces its own limits:

- Per-user daily request limit.
- Maximum token budget per question, covering all calls in the workflow.
- Maximum of three model calls per request (Master draft, Critic review, optional Master revision).
- Hard application-level monthly spending cap, checked before each call.
- Usage logging per call: provider, model, tokens, latency, and estimated cost.
- Cache keys include model version, prompt version, and generation settings, so outdated responses are never reused.

## 7. Security and compliance

| Risk | Required protection |
|------|---------------------|
| API key theft | Keys stored in server-side secret management, never in the app |
| Unauthorized access | Authentication and per-user authorization |
| Data exposure | HTTPS in transit, encrypted storage at rest |
| Excessive requests | Rate limiting per user |
| Sensitive conversations | Stated retention period, and a user option to delete conversations |
| Prompt injection | User input and model output are treated as untrusted; the Critic's JSON is validated, and no model output can trigger actions |
| Provider data use | Provider data policies and multi-model terms reviewed before launch |

Users are told their questions are sent to third-party AI providers. Each user either uses their own API key or the service's paid plan. Accounts are not pooled.

## 8. Data model

| Table | Key fields |
|-------|------------|
| `users` | id, created_at, daily_limit |
| `conversations` | id, user_id, created_at, deleted_at |
| `requests` | id, conversation_id, question, state, created_at, completed_at |
| `model_calls` | id, request_id, role, provider, model, prompt_version, tokens_in, tokens_out, latency_ms, cost_usd, status |
| `critic_reviews` | id, model_call_id, verdict, issues (JSON), validated |
| `final_answers` | request_id, text, path (`master_only` or `revised`), disagreement_note |
| `eval_runs` | id, condition (`A` or `B`), prompt_set_version, created_at |
| `eval_scores` | eval_run_id, question_id, scorer_id, accuracy, instruction_following, clarity, hallucination (y/n), notes |

## 9. API design

| Method and path | Purpose |
|-----------------|---------|
| `POST /chat` | Submit a question; returns `request_id` and final result, or `FAILED` with fallback |
| `GET /requests/{id}` | Fetch state and result for a request (supports re-fetch after network drop) |
| `GET /conversations` | List the user's conversations |
| `GET /conversations/{id}` | Fetch one conversation's messages |
| `DELETE /conversations/{id}` | Delete a conversation and its messages |

## 10. User journey

1. User opens the app and types a question in the single chat screen.
2. App sends the question to `POST /chat` and shows "Drafting answer…".
3. Backend moves through the states, and the app shows the current state as "Checking the draft…" or "Revising…".
4. The final answer appears. If the Critic found issues that were fixed, a short note says so. If review was unavailable or inconclusive, the note says that instead.
5. If the connection drops, the app re-fetches the request by ID on reconnect.

## 11. Monitoring

- Log every model call with provider, latency, tokens, cost, and status.
- Alert on error rate above a threshold, on any request exceeding the time budget, and on daily spend above a set percentage of the cap.
- Track the share of requests that end in `FAILED` or `uncertain`.

## 12. Evaluation plan

**Primary question:** Does the Critic step improve answers compared with the Master alone, and at what cost?

**Design**
- **Test set:** 40 questions across 4 categories: factual, multi-part instruction, ambiguous request, and a request containing a false premise. Freeze the set before running anything.
- **Experiment A:** Master only.
- **Experiment B:** Master + Critic + revision, using the same prompts and generation settings.
- **Controls:** Same token budget guidance, same generation settings, and blind scoring. Scorers see answer pairs with labels removed.

**Metrics**
- Accuracy (1 to 5 rubric).
- Instruction-following (1 to 5).
- Clarity (1 to 5).
- Hallucination rate (any unsupported factual claim, yes or no).
- Errors introduced during revision (answer was correct in A and wrong in B).
- Critic detection rate (issues the Critic flagged that scorers confirmed as real).
- Latency per request and cost per completed question.

**Reviewers:** Score all 40 answer pairs if practical. If not, score a clearly labeled sample and state the sample size in the report.

**Reporting:** Publish the actual results, including the cases where the Critic made an answer worse. Treat results as preliminary: 40 questions are a pilot, not proof of broad reliability.

## 13. Milestones

| Week | Deliverable | Acceptance criteria |
|------|-------------|---------------------|
| 1 | Frozen 40-question set, rubric, FastAPI skeleton, one model connected | One question returns one answer from Provider A |
| 2 | Master conversation handling, stored history, error handling | Conversation persists; a forced API error returns `FAILED` cleanly |
| 3 | Critic connected from Provider B, structured output, revision loop, limits | End-to-end run passes with one question; invalid JSON handled |
| 4 | Android chat screen, status display, final answer and note | App completes one full request on a test device |
| 5 | Usage tracking, Experiments A and B, scoring | All 40 questions run in both conditions; scores recorded |
| 6 | Bug fixes, README, evaluation report, demo video | Report published; repo public and pinned |

**Build order:** Start with the end-to-end backend prototype (Prototype 001: one question, two providers, one answer) before building the Android screen.

## 14. Risks

| Risk | Mitigation |
|------|------------|
| Costs rise with usage | Application-level caps, three-call limit, cheap models during development |
| Provider terms or prices change | Review terms before launch; keep the provider layer swappable |
| Critic makes answers worse | Measured in Experiment B; if it doesn't help, the report says so |
| Revision introduces new errors | Revise only on specific issues; track errors introduced during revision |
| Six weeks is too short | Scope fixed to v1; Android and evaluation can slip without blocking the backend |
| Both models share a blind spot | Different providers, and the evaluation measures outcomes directly |

## 15. Success criteria

- One question passes through the full workflow with two providers and returns one answer.
- Experiments A and B are complete on the 40-question set, with recorded scores and costs.
- The evaluation report states the result, whether positive, negative, or mixed.
- The repo, report, and demo are published and linked from the portfolio.

## 16. Decisions for later versions

- Research tool use for the Master (Version 2 candidate, added only if v1 results justify it).
- Voice and image input.
- Background job processing with Redis and workers.
- Push notifications via Firebase Cloud Messaging.
- Investigating background interaction with installed consumer apps is a separate research question and is not part of this product.

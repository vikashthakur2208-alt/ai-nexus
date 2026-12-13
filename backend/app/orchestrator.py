"""Prototype 001 orchestration: Master -> Critic -> at most one revision.

Workflow states and failure handling follow proposal sections 4.1-4.3.
Hard limit: at most 3 model calls per request (proposal section 6).
Providers are injected, so tests use fakes and make no real calls.
"""
from dataclasses import dataclass
from enum import Enum

from app.critic_schema import CriticReview, validate_critic_output


class WorkflowState(str, Enum):
    RECEIVED = "RECEIVED"
    MASTER_PROCESSING = "MASTER_PROCESSING"
    CRITIC_REVIEWING = "CRITIC_REVIEWING"
    MASTER_REVISING = "MASTER_REVISING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"


@dataclass
class OrchestratorResult:
    request_id: str
    state: str
    final_text: str | None = None
    path: str | None = None  # master_only | revised
    disagreement_note: str = ""
    critic_review: CriticReview | None = None
    model_calls: int = 0
    error: str | None = None


class Orchestrator:
    def __init__(self, master, critic, settings=None):
        self.master = master
        self.critic = critic
        self.settings = settings
        self.max_calls = int(getattr(settings, "max_model_calls_per_request", 3) or 3)
        self.max_calls = min(self.max_calls, 3)

    def run(self, request_id: str, question: str) -> OrchestratorResult:
        result = OrchestratorResult(request_id=request_id, state=WorkflowState.RECEIVED.value)
        if not question or not question.strip():
            result.state = WorkflowState.FAILED.value
            result.error = "Question is empty."
            return result

        # Master draft. If the first draft fails, no partial answer.
        result.state = WorkflowState.MASTER_PROCESSING.value
        result.model_calls += 1
        try:
            draft = self.master.draft(question)
        except Exception as exc:
            result.state = WorkflowState.FAILED.value
            result.error = f"Master failed on the first draft: {exc}"
            return result
        if not draft:
            result.state = WorkflowState.FAILED.value
            result.error = "Master returned an empty draft."
            return result

        # Critic review, with one retry on timeout/invalid output.
        result.state = WorkflowState.CRITIC_REVIEWING.value
        review = None
        last_error = None
        while result.model_calls < self.max_calls:
            result.model_calls += 1
            try:
                raw = self.critic.review(question, draft)
                review = validate_critic_output(raw)
                last_error = None
                break
            except Exception as exc:  # timeout, provider error, invalid JSON/schema
                last_error = exc
                review = None
                # loop retries once if call budget remains
        if review is None:
            # Retries exhausted (or budget spent): return Master draft.
            result.state = WorkflowState.COMPLETED.value
            result.path = "master_only"
            result.final_text = draft
            if isinstance(last_error, ValueError):
                result.disagreement_note = "Critic review was inconclusive (invalid output after retry); returned the Master draft."
            else:
                result.disagreement_note = "Critic review unavailable after retry; returned the Master draft."
            result.error = str(last_error) if last_error else None
            return result

        result.critic_review = review
        if review.verdict == "accept":
            result.state = WorkflowState.COMPLETED.value
            result.path = "master_only"
            result.final_text = draft
            return result
        if review.verdict == "uncertain":
            result.state = WorkflowState.COMPLETED.value
            result.path = "master_only"
            result.final_text = draft
            result.disagreement_note = "Critic review was inconclusive; returned the Master draft."
            return result

        # verdict == revise: one revision, only from issues/recommendations.
        if result.model_calls >= self.max_calls:
            result.state = WorkflowState.COMPLETED.value
            result.path = "master_only"
            result.final_text = draft
            result.disagreement_note = "Critic requested revision but the 3-call limit was reached; returned the Master draft."
            return result
        result.state = WorkflowState.MASTER_REVISING.value
        result.model_calls += 1
        try:
            revised = self.master.revise(question, draft, review)
        except Exception as exc:
            result.state = WorkflowState.COMPLETED.value
            result.path = "master_only"
            result.final_text = draft
            result.disagreement_note = f"Revision failed ({exc}); returned the Master draft."
            return result
        result.state = WorkflowState.COMPLETED.value
        result.path = "revised"
        result.final_text = revised
        result.disagreement_note = "Critic found issues and the Master revised the draft."
        return result

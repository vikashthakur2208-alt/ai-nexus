"""Validate the Critic structured output (proposal section 4.2).

Invalid JSON or schema violations raise ValueError. The orchestrator
retries once, then treats the review as uncertain.
"""
import json
from typing import Any, Literal

from pydantic import BaseModel, ValidationError, model_validator


class CriticIssue(BaseModel):
    type: Literal["factual_error", "unsupported_claim", "missed_instruction", "other"]
    description: str
    severity: Literal["low", "medium", "high"]
    evidence: str | None = None

    @model_validator(mode="after")
    def _high_severity_needs_evidence(self):
        if self.severity == "high" and self.type == "factual_error" and not (self.evidence or "").strip():
            raise ValueError("high-severity factual_error requires evidence")
        return self


class CriticReview(BaseModel):
    verdict: Literal["accept", "revise", "uncertain"]
    issues: list[CriticIssue] = []
    recommendations: list[str] = []

    @model_validator(mode="after")
    def _verdict_rules(self):
        if self.verdict == "accept" and self.issues:
            raise ValueError("verdict=accept must have no issues")
        if self.verdict == "revise" and not self.recommendations:
            raise ValueError("verdict=revise requires at least one recommendation")
        return self


def validate_critic_output(raw: Any) -> CriticReview:
    if isinstance(raw, CriticReview):
        return raw
    if isinstance(raw, str):
        try:
            data = json.loads(raw)
        except json.JSONDecodeError as exc:
            raise ValueError(f"Critic output is not valid JSON: {exc}") from exc
    elif isinstance(raw, dict):
        data = raw
    else:
        raise ValueError(f"Unsupported Critic output type: {type(raw).__name__}")
    try:
        return CriticReview.model_validate(data)
    except ValidationError as exc:
        raise ValueError(f"Critic output failed schema validation: {exc}") from exc

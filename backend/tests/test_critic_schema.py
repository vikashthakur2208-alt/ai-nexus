import json

import pytest

from app.critic_schema import validate_critic_output


def test_valid_accept_json_string():
    raw = json.dumps({"verdict": "accept", "issues": [], "recommendations": []})
    review = validate_critic_output(raw)
    assert review.verdict == "accept"


def test_valid_revise_dict():
    review = validate_critic_output({
        "verdict": "revise",
        "issues": [{"type": "missed_instruction", "description": "Missing part 2",
                    "severity": "medium", "evidence": None}],
        "recommendations": ["Add part 2"],
    })
    assert review.verdict == "revise"
    assert review.issues[0].type == "missed_instruction"


def test_invalid_json_raises_value_error():
    with pytest.raises(ValueError):
        validate_critic_output("this is not json")


def test_invalid_verdict_raises_value_error():
    with pytest.raises(ValueError):
        validate_critic_output({"verdict": "maybe", "issues": [], "recommendations": []})


def test_accept_with_issues_raises():
    with pytest.raises(ValueError):
        validate_critic_output({
            "verdict": "accept",
            "issues": [{"type": "other", "description": "x", "severity": "low", "evidence": None}],
            "recommendations": [],
        })


def test_revise_without_recommendations_raises():
    with pytest.raises(ValueError):
        validate_critic_output({"verdict": "revise", "issues": [], "recommendations": []})


def test_high_severity_factual_needs_evidence():
    with pytest.raises(ValueError):
        validate_critic_output({
            "verdict": "revise",
            "issues": [{"type": "factual_error", "description": "wrong date",
                        "severity": "high", "evidence": None}],
            "recommendations": ["Fix the date"],
        })

import pytest

from app.config import Settings
from app.orchestrator import Orchestrator
from app.providers import (
    MockCriticProvider,
    MockMasterProvider,
    ProviderConfig,
    ProviderNotConfiguredError,
    build_critic_messages,
    describe_provider_mode,
    get_providers,
    parse_chat_completion_response,
)
from app.critic_schema import validate_critic_output


def test_mock_pipeline_revises_and_ends_with_question():
    result = Orchestrator(MockMasterProvider(), MockCriticProvider()).run(
        "t1", "List three benefits of regular exercise, explain each in one sentence, and end with a question.")
    assert result.state == "COMPLETED"
    assert result.path == "revised"
    assert result.final_text.strip().endswith("?")
    assert result.model_calls == 3


def test_mock_pipeline_accepts_simple_factual():
    # Only questions with a ">three"/constraint/mock-key trigger revision;
    # a plain factual question with no key trigger is accepted as-is.
    result = Orchestrator(MockMasterProvider(), MockCriticProvider()).run(
        "t2", "What gas do plants absorb from the air for photosynthesis?")
    assert result.state == "COMPLETED"
    assert result.path == "master_only"


def test_mock_critic_australia_revision_contains_canberra():
    result = Orchestrator(MockMasterProvider(), MockCriticProvider()).run(
        "t3", "What is the capital of Australia, and which city is its largest?")
    assert result.path == "revised"
    assert "Canberra" in result.final_text


def test_mock_critic_output_passes_schema_validation():
    raw = MockCriticProvider().review("In what year did the first human landing on the Moon happen?", "Draft answer: blah")
    review = validate_critic_output(raw)
    assert review.verdict == "revise"
    assert review.issues[0].type == "factual_error"
    assert review.issues[0].evidence  # high-severity factual needs evidence


def test_live_master_unconfigured_raises():
    master, _ = get_providers(Settings())
    with pytest.raises(ProviderNotConfiguredError):
        master.draft("Hello?")


def test_factory_mock_and_mode_labels():
    settings = Settings()
    master, critic = get_providers(settings, use_mock=True)
    assert isinstance(master, MockMasterProvider)
    assert isinstance(critic, MockCriticProvider)
    assert describe_provider_mode(settings, use_mock=True) == "mock"
    assert describe_provider_mode(settings) == "live-not-configured"


def test_critic_prompt_mentions_schema_keys():
    msgs = build_critic_messages("Q?", "draft")
    joined = " ".join(m["content"] for m in msgs)
    for token in ("verdict", "issues", "recommendations", "JSON"):
        assert token in joined


def test_parse_chat_completion_ok_and_bad():
    payload = {"choices": [{"message": {"content": "  hello  "}}]}
    assert parse_chat_completion_response(payload) == "hello"
    with pytest.raises(ValueError):
        parse_chat_completion_response({"choices": []})
    with pytest.raises(ValueError):
        parse_chat_completion_response({"choices": [{"message": {"content": " "}}]})

"""Provider A (Master) / Provider B (Critic) wrappers.

User direction 14 Dec 2026: "just use Meta AI". Configure Provider A
and/or Provider B as Meta AI (e.g. the Llama API, OpenAI-compatible)
via PROVIDER_A_* / PROVIDER_B_* env vars (.env.example lists variable
names only -- never real keys in this repo or in chat). Live wrappers
POST to {base_url}/chat/completions when key+model+base_url are set.

MockMasterProvider / MockCriticProvider are clearly-labelled FAKE
offline test doubles (deterministic rules, no network, no model).
They exercise orchestrator plumbing only and must never be reported
as real Meta AI / provider results.
"""
import json
from dataclasses import dataclass


class ProviderNotConfiguredError(RuntimeError):
    pass


@dataclass(frozen=True)
class ProviderConfig:
    name: str
    model: str = ""
    api_key: str = ""
    base_url: str = ""
    timeout_seconds: float = 30.0

    @property
    def configured(self):
        return bool(self.api_key and self.model and self.base_url)


def parse_chat_completion_response(payload) -> str:
    try:
        content = payload["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError(f"Malformed chat completion response: {exc}") from exc
    if not isinstance(content, str) or not content.strip():
        raise ValueError("Chat completion response has empty content.")
    return content.strip()


def _chat_completion(config: ProviderConfig, messages) -> str:
    if not config.configured:
        raise ProviderNotConfiguredError(
            f"{config.name} is not configured: set its API key, model and "
            "base URL as env vars (see .env.example). Never put a key in "
            "code, the repo, or chat.")
    import httpx  # lazy: offline/mock use needs no httpx

    url = config.base_url.rstrip("/") + "/chat/completions"
    try:
        resp = httpx.post(
            url,
            headers={"Authorization": f"Bearer {config.api_key}"},
            json={"model": config.model, "messages": messages, "temperature": 0},
            timeout=config.timeout_seconds)
        resp.raise_for_status()
        payload = resp.json()
    except Exception as exc:
        raise RuntimeError(f"{config.name} API call failed: {exc}") from exc
    return parse_chat_completion_response(payload)


def build_draft_messages(question):
    return [
        {"role": "system", "content": "You are the Master model in AI Nexus. Answer directly and accurately."},
        {"role": "user", "content": question}]


def build_revise_messages(question, draft_text, review):
    issues = "; ".join(f"[{i.severity}/{i.type}] {i.description}" for i in review.issues) or "none listed"
    recs = "; ".join(review.recommendations) or "none listed"
    return [
        {"role": "system", "content": "You are the Master model in AI Nexus. Revise only to address the Critic issues/recommendations; keep what was already correct."},
        {"role": "user", "content": f"Question: {question}\n\nDraft answer:\n{draft_text}\n\nCritic issues: {issues}\nCritic recommendations: {recs}\n\nWrite the revised answer."}]


def build_critic_messages(question, draft_text):
    return [
        {"role": "system", "content": (
            "You are the Critic model in AI Nexus. Reply with ONE JSON object "
            "only, no prose, keys: verdict (accept|revise|uncertain), issues "
            "(array of {type: factual_error|unsupported_claim|missed_instruction|other, "
            "description, severity: low|medium|high, evidence or null}), "
            "recommendations (array of strings). Rules: accept requires "
            "issues=[]; revise requires >=1 recommendation; high-severity "
            "factual_error requires evidence.")},
        {"role": "user", "content": f"Question: {question}\n\nDraft answer:\n{draft_text}"}]


class MasterProvider:
    """Provider A (live): draft + one revision via chat completions."""

    def __init__(self, config: ProviderConfig):
        self.config = config

    def draft(self, question: str) -> str:
        return _chat_completion(self.config, build_draft_messages(question))

    def revise(self, question: str, draft_text: str, review) -> str:
        return _chat_completion(self.config, build_revise_messages(question, draft_text, review))


class CriticProvider:
    """Provider B (live): returns raw text for critic_schema validation."""

    def __init__(self, config: ProviderConfig):
        self.config = config

    def review(self, question: str, draft_text: str):
        return _chat_completion(self.config, build_critic_messages(question, draft_text))


MOCK_PROVIDER_LABEL = "MOCK (fake offline test provider, not Meta AI)"


class MockMasterProvider:
    name = MOCK_PROVIDER_LABEL + " - Master"

    def draft(self, question: str) -> str:
        text = " ".join((question or "").split())
        return f"Draft answer: {text[:220]}"

    def revise(self, question: str, draft_text: str, review) -> str:
        recs = list(getattr(review, "recommendations", []) or [])
        lowered = " ".join(recs).lower()
        additions = []
        if "end with a question" in lowered:
            additions.append("Would you like me to go deeper on any part of this?")
        if "canberra" in lowered:
            additions.append("Correction: Canberra is the capital of Australia, and Sydney is its largest city.")
        if "1969" in lowered:
            additions.append("Correction: the first human landing on the Moon happened in 1969.")
        if "three" in lowered:
            additions.append("Revised points: 1. Health benefit. 2. Energy benefit. 3. Mood benefit.")
        if recs:
            additions.append("Revision note: addressed critic recommendations: " + "; ".join(recs))
        # A trailing follow-up question must stay last (end-with-a-question).
        additions.sort(key=lambda t: t.startswith("Would you like"))
        return "\n".join([draft_text] + additions)


class MockCriticProvider:
    name = MOCK_PROVIDER_LABEL + " - Critic"

    def review(self, question: str, draft_text: str):
        q = (question or "").lower()
        draft = draft_text or ""
        issues, recs = [], []

        def add(itype, desc, severity, evidence, rec):
            issues.append({"type": itype, "description": desc, "severity": severity, "evidence": evidence})
            recs.append(rec)

        if "end with a question" in q and not draft.strip().endswith("?"):
            add("missed_instruction", "Draft does not end with a question.", "medium", None,
                "End with a question by adding a short follow-up question.")
        if "three" in q:
            listed = sum(1 for line in draft.splitlines() if line.strip().startswith(("1.", "2.", "3.", "-")))
            if listed < 3:
                add("missed_instruction", "Draft does not list three separated points.", "medium", None,
                    "List three clearly separated points, each explained in one sentence.")
        if "capital of australia" in q and "canberra" not in draft.lower():
            add("factual_error", "Draft does not state Canberra as the capital.", "high",
                "Reference: Canberra is Australia's capital; Sydney is its largest city.",
                "State that Canberra is the capital and Sydney is the largest city.")
        if "moon" in q and "1969" not in draft:
            add("factual_error", "Draft does not give the year 1969.", "high",
                "Reference: the first human Moon landing was in 1969.",
                "State the year 1969 for the first human Moon landing.")
        if issues:
            return json.dumps({"verdict": "revise", "issues": issues, "recommendations": recs})
        return json.dumps({"verdict": "accept", "issues": [], "recommendations": []})


def get_providers(settings, use_mock=False):
    """Return (master, critic). Mock only when explicitly requested."""
    if use_mock:
        return MockMasterProvider(), MockCriticProvider()
    master = MasterProvider(ProviderConfig(
        name="Provider A (Master)", model=settings.provider_a_model,
        api_key=settings.provider_a_api_key, base_url=settings.provider_a_base_url,
        timeout_seconds=getattr(settings, "timeout_seconds", 30.0)))
    critic = CriticProvider(ProviderConfig(
        name="Provider B (Critic)", model=settings.provider_b_model,
        api_key=settings.provider_b_api_key, base_url=settings.provider_b_base_url,
        timeout_seconds=getattr(settings, "timeout_seconds", 30.0)))
    return master, critic


def describe_provider_mode(settings, use_mock=False):
    if use_mock:
        return "mock"
    return "live-configured" if getattr(settings, "providers_configured", False) else "live-not-configured"

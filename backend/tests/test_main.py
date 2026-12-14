from fastapi.testclient import TestClient

from app.main import app, get_orchestrator
from app.orchestrator import OrchestratorResult


class FakeOrchestrator:
    def run(self, request_id, question):
        return OrchestratorResult(
            request_id=request_id, state="COMPLETED",
            final_text="Fake final answer.", path="master_only",
            disagreement_note="", model_calls=2)


def test_health():
    client = TestClient(app)
    assert client.get("/health").json() == {"status": "ok"}


def test_post_chat_with_fake_orchestrator():
    app.dependency_overrides[get_orchestrator] = lambda: FakeOrchestrator()
    try:
        client = TestClient(app)
        resp = client.post("/chat", json={"question": "Hello?"})
        assert resp.status_code == 200
        body = resp.json()
        assert body["state"] == "COMPLETED"
        assert body["final_text"] == "Fake final answer."
        assert body["request_id"]
        assert body["model_calls"] == 2
    finally:
        app.dependency_overrides.clear()


def test_post_chat_unconfigured_providers_clean_failed():
    app.dependency_overrides.clear()
    client = TestClient(app, raise_server_exceptions=False)
    resp = client.post("/chat", json={"question": "Hello?"})
    assert resp.status_code == 200
    body = resp.json()
    assert body["state"] == "FAILED"
    assert body["final_text"] is None


def test_providers_endpoint_mock_mode(monkeypatch):
    monkeypatch.setenv("USE_MOCK_PROVIDERS", "1")
    app.dependency_overrides.clear()
    client = TestClient(app)
    body = client.get("/providers").json()
    assert body["mode"] == "mock"
    assert "api_key" not in str(body).lower()


def test_providers_endpoint_live_not_configured(monkeypatch):
    monkeypatch.delenv("USE_MOCK_PROVIDERS", raising=False)
    monkeypatch.delenv("PROVIDER_A_API_KEY", raising=False)
    monkeypatch.delenv("PROVIDER_B_API_KEY", raising=False)
    app.dependency_overrides.clear()
    client = TestClient(app)
    body = client.get("/providers").json()
    assert body["mode"] == "live-not-configured"
    assert body["provider_a_configured"] is False

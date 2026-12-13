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

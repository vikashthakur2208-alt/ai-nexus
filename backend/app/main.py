"""FastAPI app: POST /chat, GET /health, GET /providers (proposal s9).

v1 runs synchronously. Storage is in-memory only; PostgreSQL is a
later milestone. Default mode is live providers from env (Meta AI if
configured that way); an unconfigured live server returns a clean
FAILED state. Set USE_MOCK_PROVIDERS=1 only for local demo/tests --
mock providers are FAKE offline test doubles, not Meta AI.
"""
import uuid

from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field

from app.config import Settings
from app.orchestrator import Orchestrator, OrchestratorResult
from app.providers import describe_provider_mode, get_providers


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)


class ChatResponse(BaseModel):
    request_id: str
    state: str
    final_text: str | None = None
    path: str | None = None
    disagreement_note: str = ""
    model_calls: int = 0
    error: str | None = None


def get_orchestrator() -> Orchestrator:
    settings = Settings.from_env()
    master, critic = get_providers(
        settings, use_mock=settings.use_mock_providers)
    return Orchestrator(master=master, critic=critic, settings=settings)


app = FastAPI(title="AI Nexus")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/providers")
def providers():
    """Provider mode/configured flags only -- never keys or secrets."""
    settings = Settings.from_env()
    return {
        "mode": describe_provider_mode(settings, use_mock=settings.use_mock_providers),
        "provider_a_configured": bool(settings.provider_a_api_key and settings.provider_a_model and settings.provider_a_base_url),
        "provider_b_configured": bool(settings.provider_b_api_key and settings.provider_b_model and settings.provider_b_base_url),
        "provider_a_model": settings.provider_a_model or None,
        "provider_b_model": settings.provider_b_model or None,
    }


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest,
         orchestrator: Orchestrator = Depends(get_orchestrator)) -> ChatResponse:
    result: OrchestratorResult = orchestrator.run(str(uuid.uuid4()), payload.question)
    return ChatResponse(
        request_id=result.request_id, state=result.state,
        final_text=result.final_text, path=result.path,
        disagreement_note=result.disagreement_note,
        model_calls=result.model_calls, error=result.error)

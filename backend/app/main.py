"""FastAPI app: POST /chat (proposal section 9).

v1 runs synchronously (proposal section 4.1). Storage in this skeleton
is in-memory only; PostgreSQL persistence is a later milestone.
"""
import uuid

from fastapi import Depends, FastAPI
from pydantic import BaseModel, Field

from app.config import Settings
from app.orchestrator import Orchestrator, OrchestratorResult
from app.providers import CriticProvider, MasterProvider, ProviderConfig


class ChatRequest(BaseModel):
    question: str = Field(min_length=1)


class ChatResponse(BaseModel):
    request_id: str
    state: str
    final_text: str | None = None
    path: str | None = None
    disagreement_note: str = ""
    error: str | None = None


def get_orchestrator() -> Orchestrator:
    settings = Settings.from_env()
    master = MasterProvider(ProviderConfig(
        name="Provider A (Master)", model=settings.provider_a_model,
        api_key=settings.provider_a_api_key, base_url=settings.provider_a_base_url))
    critic = CriticProvider(ProviderConfig(
        name="Provider B (Critic)", model=settings.provider_b_model,
        api_key=settings.provider_b_api_key, base_url=settings.provider_b_base_url))
    return Orchestrator(master=master, critic=critic, settings=settings)


app = FastAPI(title="AI Nexus")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/chat", response_model=ChatResponse)
def chat(payload: ChatRequest,
         orchestrator: Orchestrator = Depends(get_orchestrator)) -> ChatResponse:
    result: OrchestratorResult = orchestrator.run(str(uuid.uuid4()), payload.question)
    return ChatResponse(
        request_id=result.request_id, state=result.state,
        final_text=result.final_text, path=result.path,
        disagreement_note=result.disagreement_note, error=result.error)

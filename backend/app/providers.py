"""Provider A / Provider B wrappers.

Providers are not chosen yet, so these wrappers deliberately do not make
real calls. Once Provider A (Master) and Provider B (Critic) are chosen,
wire each official API here, reading the key and model name from the
environment via config.Settings. Never hard-code keys.
Tests inject fake providers with the same interface instead.
"""
from dataclasses import dataclass


class ProviderNotConfiguredError(RuntimeError):
    pass


@dataclass(frozen=True)
class ProviderConfig:
    name: str
    model: str = ""
    api_key: str = ""
    base_url: str = ""


class MasterProvider:
    """Provider A: drafts the answer and performs the one revision."""

    def __init__(self, config: ProviderConfig):
        self.config = config

    def _require_configured(self):
        if not (self.config.api_key and self.config.model):
            raise ProviderNotConfiguredError(
                f"{self.config.name} is not configured: set its API key and "
                "model name as environment variables (see .env.example)."
            )
        raise ProviderNotConfiguredError(
            f"{self.config.name} official API is not wired yet: choose the "
            "provider first, then implement its official endpoint here."
        )

    def draft(self, question: str) -> str:
        self._require_configured()
        raise AssertionError("unreachable")

    def revise(self, question: str, draft_text: str, review) -> str:
        self._require_configured()
        raise AssertionError("unreachable")


class CriticProvider:
    """Provider B: returns structured review data for critic_schema."""

    def __init__(self, config: ProviderConfig):
        self.config = config

    def review(self, question: str, draft_text: str):
        if not (self.config.api_key and self.config.model):
            raise ProviderNotConfiguredError(
                f"{self.config.name} is not configured: set its API key and "
                "model name as environment variables (see .env.example)."
            )
        raise ProviderNotConfiguredError(
            f"{self.config.name} official API is not wired yet: choose the "
            "provider first, then implement its official endpoint here."
        )

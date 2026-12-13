"""Configuration from environment variables only.

Real API keys must never be committed. .env.example lists variable
names only; set real values in the shell or a secret manager.
"""
import os
from dataclasses import dataclass


def _get_int(name, default):
    raw = os.environ.get(name, "")
    return int(raw) if raw.strip() else default


def _get_float(name, default):
    raw = os.environ.get(name, "")
    return float(raw) if raw.strip() else default


@dataclass(frozen=True)
class Settings:
    provider_a_model: str = ""
    provider_a_api_key: str = ""
    provider_a_base_url: str = ""
    provider_b_model: str = ""
    provider_b_api_key: str = ""
    provider_b_base_url: str = ""
    timeout_seconds: float = 30.0
    max_retries: int = 1
    max_model_calls_per_request: int = 3
    daily_request_limit_per_user: int = 50
    monthly_spend_cap_usd: float = 20.0
    max_tokens_per_question: int = 4000

    @classmethod
    def from_env(cls):
        return cls(
            provider_a_model=os.environ.get("PROVIDER_A_MODEL", ""),
            provider_a_api_key=os.environ.get("PROVIDER_A_API_KEY", ""),
            provider_a_base_url=os.environ.get("PROVIDER_A_BASE_URL", ""),
            provider_b_model=os.environ.get("PROVIDER_B_MODEL", ""),
            provider_b_api_key=os.environ.get("PROVIDER_B_API_KEY", ""),
            provider_b_base_url=os.environ.get("PROVIDER_B_BASE_URL", ""),
            timeout_seconds=_get_float("REQUEST_TIMEOUT_SECONDS", 30.0),
            max_model_calls_per_request=_get_int("MAX_MODEL_CALLS_PER_REQUEST", 3),
            daily_request_limit_per_user=_get_int("DAILY_REQUEST_LIMIT_PER_USER", 50),
            monthly_spend_cap_usd=_get_float("MONTHLY_SPEND_CAP_USD", 20.0),
            max_tokens_per_question=_get_int("MAX_TOKENS_PER_QUESTION", 4000),
        )

    @property
    def providers_configured(self):
        return bool(self.provider_a_api_key and self.provider_b_api_key
                    and self.provider_a_model and self.provider_b_model)

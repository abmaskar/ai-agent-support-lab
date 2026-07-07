"""Unified LLM client – OpenAI API or Ollama (OpenAI-compatible)."""

from openai import OpenAI

from config.settings import Provider, settings


def get_llm_client() -> OpenAI:
    if settings.default_provider == Provider.OLLAMA:
        return OpenAI(
            base_url=f"{settings.ollama_base_url.rstrip('/')}/v1",
            api_key="ollama",  # Ollama ignores this; required by SDK
        )
    if settings.openai_api_key is None:
        raise ValueError(
            "OPENAI_API_KEY not set in .env. "
            "Set DEFAULT_PROVIDER=ollama for local models, or add your OpenAI key."
        )
    return OpenAI(api_key=settings.openai_api_key.get_secret_value())


def get_model_name() -> str:
    return settings.get_active_model()


def is_local() -> bool:
    return settings.default_provider == Provider.OLLAMA

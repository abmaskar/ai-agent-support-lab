"""Central configuration – loads from .env and provides typed settings."""

from enum import Enum
from functools import lru_cache
from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

PROJECT_ROOT = Path(__file__).resolve().parent.parent
ENV_FILE = PROJECT_ROOT / ".env"


class Provider(str, Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"
    GOOGLE = "google"
    OLLAMA = "ollama"
    HUGGINGFACE = "huggingface"


class VectorDB(str, Enum):
    CHROMA = "chroma"
    FAISS = "faiss"
    LANCEDB = "lancedb"
    PINECONE = "pinecone"
    QDRANT = "qdrant"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(ENV_FILE),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Providers
    openai_api_key: SecretStr | None = None
    anthropic_api_key: SecretStr | None = None
    google_api_key: SecretStr | None = None
    huggingface_api_key: SecretStr | None = None
    ollama_base_url: str = "http://localhost:11434"

    default_provider: Provider = Provider.OLLAMA
    openai_model: str = "gpt-4o-mini"
    anthropic_model: str = "claude-sonnet-4-6"
    google_model: str = "gemini-2.5-flash"
    # Local (learning): qwen2.5:3b recommended for better RAG; qwen2:0.5b = minimal
    ollama_model: str = "qwen2.5:3b"
    ollama_tool_model: str = "llama3.2:3b"  # tool calling; fallback: llama3.2:1b

    # Embeddings
    embedding_provider: Provider = Provider.OPENAI
    embedding_model: str = "text-embedding-3-small"

    # Vector DB
    vector_db: VectorDB = VectorDB.CHROMA
    chroma_persist_dir: str = "./data/chroma"
    pinecone_api_key: SecretStr | None = None
    pinecone_index: str = "ai-engineer"
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: SecretStr | None = None

    # LangSmith
    langchain_tracing_v2: bool = False
    langchain_api_key: SecretStr | None = None
    langchain_project: str = "ai-engineer-learning"

    # App
    log_level: str = "INFO"
    max_tokens: int = 4096
    temperature: float = 0.7
    request_timeout: int = 60
    daily_cost_limit_usd: float = Field(default=5.0, ge=0)

    def get_active_model(self) -> str:
        return {
            Provider.OPENAI: self.openai_model,
            Provider.ANTHROPIC: self.anthropic_model,
            Provider.GOOGLE: self.google_model,
            Provider.OLLAMA: self.ollama_model,
        }.get(self.default_provider, self.openai_model)

    def has_provider_key(self, provider: Provider | None = None) -> bool:
        provider = provider or self.default_provider
        key_map = {
            Provider.OPENAI: self.openai_api_key,
            Provider.ANTHROPIC: self.anthropic_api_key,
            Provider.GOOGLE: self.google_api_key,
            Provider.HUGGINGFACE: self.huggingface_api_key,
            Provider.OLLAMA: True,  # local, no key
        }
        val = key_map.get(provider)
        if val is True:
            return True
        if val is None:
            return False
        secret = val.get_secret_value()
        placeholders = ("sk-...", "sk-ant-...", "hf_...", "lsv2_...")
        return secret != "" and not secret.endswith("...")


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

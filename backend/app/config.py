import os
from dataclasses import dataclass
from functools import lru_cache


@dataclass(frozen=True)
class Settings:
    app_name: str = "The Lenny Growth Assistant"
    environment: str = "local"
    database_url: str = "postgresql+psycopg://lenny:lenny@postgres:5432/lenny"
    llm_provider: str = "ollama"
    ollama_base_url: str = "http://ollama:11434"
    ollama_model: str = "llama3.2:3b"
    openai_api_key: str | None = None
    openai_model: str = "gpt-4o-mini"
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-3-5-haiku-latest"
    request_timeout_seconds: int = 45
    max_context_chunks: int = 6
    artifact_max_chars: int = 30000
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173"
    log_level: str = "INFO"


@lru_cache
def get_settings() -> Settings:
    return Settings(
        app_name=os.getenv("APP_NAME", Settings.app_name),
        environment=os.getenv("ENVIRONMENT", Settings.environment),
        database_url=os.getenv("DATABASE_URL", Settings.database_url),
        llm_provider=os.getenv("LLM_PROVIDER", Settings.llm_provider).lower(),
        ollama_base_url=os.getenv("OLLAMA_BASE_URL", Settings.ollama_base_url),
        ollama_model=os.getenv("OLLAMA_MODEL", Settings.ollama_model),
        openai_api_key=os.getenv("OPENAI_API_KEY") or None,
        openai_model=os.getenv("OPENAI_MODEL", Settings.openai_model),
        anthropic_api_key=os.getenv("ANTHROPIC_API_KEY") or None,
        anthropic_model=os.getenv("ANTHROPIC_MODEL", Settings.anthropic_model),
        request_timeout_seconds=int(os.getenv("REQUEST_TIMEOUT_SECONDS", Settings.request_timeout_seconds)),
        max_context_chunks=int(os.getenv("MAX_CONTEXT_CHUNKS", Settings.max_context_chunks)),
        artifact_max_chars=int(os.getenv("ARTIFACT_MAX_CHARS", Settings.artifact_max_chars)),
        cors_origins=os.getenv("CORS_ORIGINS", Settings.cors_origins),
        log_level=os.getenv("LOG_LEVEL", Settings.log_level),
    )

"""
Application configuration settings powered by Pydantic Settings.
Loads environment variables from environment or .env file with free-tier defaults.
"""
from pathlib import Path
from typing import List, Optional, Union

from pydantic import Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict

_BACKEND_ENV = Path(__file__).resolve().parent.parent / ".env"

class Settings(BaseSettings):
    # App Information
    app_name: str = "Astro Platform Backend"
    environment: str = "development"
    debug: bool = True

    # Database
    database_url: str = Field(
        default="postgresql+asyncpg://astro:astro_secret@localhost:5432/astro_db",
        description="Asyncpg database connection URL"
    )
    postgres_user: str = "astro"
    postgres_password: str = "astro_secret"
    postgres_db: str = "astro_db"

    # Optional Redis Cache (blank = in-process memory cache)
    redis_url: Optional[str] = None

    # Security & Tokens
    jwt_secret: str = "404E635266556A586E3272357538782F413F4428472B4B6250645367566B5970"
    jwt_access_minutes: int = 60
    jwt_refresh_days: int = 30
    jwt_algorithm: str = "HS256"

    # CORS Configuration
    cors_origins: Union[str, List[str]] = ["http://localhost:5173", "http://localhost:3000"]

    @field_validator("cors_origins", mode="before")
    def assemble_cors_origins(cls, v: Union[str, List[str]]) -> List[str]:
        if isinstance(v, str):
            return [i.strip() for i in v.split(",") if i.strip()]
        return v

    # LLM & AI Pipeline (Free & Local Options)
    # Providers: ollama (local default), groq (free hosted), gemini, openrouter
    llm_provider: str = "ollama"
    llm_api_key: Optional[str] = None
    llm_model_main: str = "llama3:8b"
    ollama_base_url: str = "http://localhost:11434"
    llm_max_prompt_tokens: int = 3000
    llm_max_completion_tokens: int = 1500
    reading_rate_limit_per_hour: int = 10
    reading_llm_timeout_seconds: float = 30.0

    # Embeddings & RAG (Local sentence-transformers, no paid embedding API)
    embedding_model: str = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
    embedding_dim: int = 384
    reranker_enabled: bool = False

    # Notifications (Free providers: none, email, telegram)
    notify_provider: str = "none"

    # Frontend base URL for links and verification
    vite_api_base_url: str = "http://localhost:8000/api/v1"

    model_config = SettingsConfigDict(
        env_file=(".env", str(_BACKEND_ENV)),
        env_file_encoding="utf-8",
        extra="ignore",
    )

settings = Settings()

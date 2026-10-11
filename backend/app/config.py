"""
Application configuration settings powered by Pydantic Settings.
Loads environment variables from environment or .env file.
"""
from typing import List, Union
from pydantic import Field, field_validator
from pydantic_settings import BaseSettings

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

    # Redis Cache
    redis_url: str = "redis://localhost:6379"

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

    # LLM & AI Pipeline
    llm_provider: str = "openai"
    llm_api_key: str = "dummy-key"
    llm_model_main: str = "gpt-4o"
    llm_model_fast: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    # Third Party Integrations
    geocoding_api_key: str = "dummy-key"
    payment_gateway_key: str = "dummy-key"

    # Frontend base URL for links and verification
    vite_api_base_url: str = "http://localhost:8000/api/v1"

    class Config:
        env_file = ".env"
        extra = "ignore"

settings = Settings()

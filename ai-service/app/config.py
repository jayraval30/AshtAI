"""
AI Service configuration.
Manages database credentials, LLM provider settings, embedding model configs, and security keys.
"""
from pydantic_settings import BaseSettings

class AiConfig(BaseSettings):
    port: int = 8002
    internal_api_key: str = "dev-internal-key-12345"
    postgres_user: str = "astro"
    postgres_password: str = "astro_secret"
    postgres_db: str = "astro_db"
    postgres_host: str = "localhost"
    postgres_port: int = 5432
    llm_provider: str = "openai"
    llm_api_key: str = "dummy-key"
    llm_model_main: str = "gpt-4o"
    llm_model_fast: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"

    class Config:
        env_file = ".env"
        extra = "ignore"

config = AiConfig()
# TODO: Add dynamic secret rotation and multi-provider failover

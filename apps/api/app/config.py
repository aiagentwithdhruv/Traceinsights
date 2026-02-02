import os
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "postgresql+psycopg://postgres:postgres@localhost:5432/traceinsights"
    redis_url: str = "redis://localhost:6379/0"
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    embedding_model: str = "text-embedding-3-small"
    environment: str = "dev"
    cluster_window_days: int = 7

    class Config:
        env_file = os.getenv("API_ENV_FILE", ".env")


settings = Settings()

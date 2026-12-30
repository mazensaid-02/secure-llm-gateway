
from functools import lru_cache
from typing import Literal

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_name: str = "Secure LLM Gateway"
    app_version: str = "0.1.0"

    environment: Literal["development", "testing", "production"] = "development"
    debug: bool = True

    api_v1_prefix: str = "/api/v1"

    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = "INFO"

    vllm_base_url: str = "http://localhost:8000"
    vllm_model: str
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3307
    mysql_database: str = "secure_llm_gateway"
    mysql_user: str = "secure_llm_user"
    mysql_password: str
    rate_limit_requests_per_minute: int = 60
    rate_limit_tokens_per_minute: int = 100_000
    rate_limit_max_concurrent_requests: int = 2


@lru_cache
def get_settings() -> Settings:
    return Settings()

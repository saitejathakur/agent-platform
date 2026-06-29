"""Application configuration, loaded from environment / .env file."""
from __future__ import annotations

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env", env_file_encoding="utf-8", extra="ignore"
    )

    # Anthropic
    anthropic_api_key: str | None = None
    anthropic_model: str = "claude-sonnet-4-6"

    # Agent behaviour
    max_tokens: int = 1024
    max_agent_iterations: int = 8
    system_prompt: str = (
        "You are a helpful assistant with access to tools. "
        "Use the provided tools when they help you answer accurately, "
        "and reason step by step. When you have enough information, "
        "give a clear, final answer to the user."
    )


@lru_cache
def get_settings() -> Settings:
    """Cached settings singleton."""
    return Settings()

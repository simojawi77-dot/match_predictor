"""Application configuration loaded from environment variables."""
from functools import lru_cache
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Centralised application settings (Pydantic v2)."""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # --- API keys ---
    football_api_key: str = ""
    news_api_key: str = ""
    news_api_enabled: bool = False  # Free NewsAPI is development-only
    ms_brain_enabled: bool = False  # Explicitly opt in to CPU work
    the_sports_db_api_key: str = "123"

    # --- Infrastructure ---
    database_url: str = (
        "postgresql://matchpredictor:matchpredictor@localhost:5432/matchpredictor"
    )
    redis_url: str = "redis://localhost:6379/0"
    cache_ttl: int = 300

    # --- External services ---
    football_api_base_url: str = "https://api.football-data.org/v4"
    news_api_base_url: str = "https://newsapi.org/v2"
    the_sports_db_base_url: str = "https://www.thesportsdb.com/api/v1/json"

    # --- App ---
    app_name: str = "Match Predictor API"
    app_version: str = "1.0.0"
    debug: bool = True

    # --- CORS ---
    cors_origins: list[str] = ["http://localhost:3000"]


@lru_cache
def get_settings() -> Settings:
    """Return a cached Settings instance."""
    return Settings()


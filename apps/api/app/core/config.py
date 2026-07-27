from pydantic_settings import BaseSettings
from functools import lru_cache


class Settings(BaseSettings):
    """
    Application configuration loaded from environment variables.

    All values can be overridden via:
      - apps/api/.env
      - Environment variables (takes precedence)

    LangGraph activation (Module 05):
      Set MOCK_MODE=false in .env to switch from mock orchestration to LangGraph.
    """

    # -------------------------------------------------------------------------
    # Orchestration
    # -------------------------------------------------------------------------
    mock_mode: bool = True
    """
    True  → Use mock orchestration (Modules 01-04).
    False → Use real LangGraph workflow (Module 05+).
    """

    # -------------------------------------------------------------------------
    # API
    # -------------------------------------------------------------------------
    api_title: str = "Green Vector Mission Control API"
    api_version: str = "1.0.0"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:3000"]

    # -------------------------------------------------------------------------
    # Database (Supabase — Module 04+)
    # -------------------------------------------------------------------------
    database_url: str = "sqlite:///./dev.db"
    supabase_url: str = ""
    supabase_anon_key: str = ""

    # -------------------------------------------------------------------------
    # AI (Gemini — Module 05+)
    # -------------------------------------------------------------------------
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.0-flash"

    model_config = {"env_file": "apps/api/.env", "env_file_encoding": "utf-8", "extra": "ignore"}


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()

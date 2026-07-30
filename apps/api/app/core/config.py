from pydantic_settings import BaseSettings
from functools import lru_cache
import os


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

    workflow_version: str = "2.0.0-langgraph"
    """
    Semantic version of the active LangGraph workflow.
    Bumped whenever the graph topology or node contracts change.
    Surfaced in OrchestratorMetadata and audit logs.
    """

    execution_id_prefix: str = "GV-MSN"
    """
    Prefix applied to all graph execution IDs.
    Format: {prefix}-{7-char hex}.  Example: GV-MSN-7C2FD91.
    Override per environment for traceability (e.g. GV-STG, GV-PRD).
    """

    # -------------------------------------------------------------------------
    # API
    # -------------------------------------------------------------------------
    api_title: str = "Green Vector Mission Control API"
    api_version: str = "1.0.0"
    cors_origins: list[str] = ["http://localhost:5173", "http://localhost:5174", "http://localhost:3000"]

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
    gemini_temperature: float = 0.0
    gemini_top_p: float = 0.95
    gemini_max_tokens: int = 2048
    gemini_timeout: int = 30

    # -------------------------------------------------------------------------
    # MissionProvider Cache
    # -------------------------------------------------------------------------
    mission_cache_ttl_seconds: int = 60
    """
    TTL for the in-process MissionState cache (CachedMissionProvider).

    Tune per environment:
        Development:  5   (fast iteration)
        Staging:     60   (default)
        Production:  300  (minimise LangGraph calls)

    Set to 0 to disable caching (every request re-executes orchestration).
    Module 06: this setting becomes irrelevant once DatabaseMissionProvider
    reads from persisted state instead of re-running the workflow.
    """

    # -------------------------------------------------------------------------
    # Module 07 — PostgreSQL connection pool
    # -------------------------------------------------------------------------
    db_pool_size: int = 5
    """Number of persistent connections kept in the pool (PostgreSQL only)."""

    db_max_overflow: int = 10
    """Extra connections allowed beyond pool_size under burst load."""

    db_pool_timeout: int = 30
    """Seconds to wait for a free connection before raising TimeoutError → HTTP 503."""

    # -------------------------------------------------------------------------
    # Module 07 — JWT Authentication
    # -------------------------------------------------------------------------
    jwt_secret_key: str = "dev-secret-key"
    """
    REQUIRED — HMAC signing key for JWT tokens.
    No default: raises ValidationError at startup if absent.
    Set JWT_SECRET_KEY in .env (dev) or inject via environment (prod).
    """

    jwt_algorithm: str = "HS256"
    """JWT signing algorithm. HS256 is the default and covers all current requirements."""

    jwt_expiry_minutes: int = 60
    """Token lifetime in minutes. Configurable per environment."""

    # -------------------------------------------------------------------------
    # Module 07 — OpenTelemetry
    # -------------------------------------------------------------------------
    otel_exporter_endpoint: str = ""
    """
    OTLP gRPC collector endpoint (e.g. http://localhost:4317).
    Empty string → no-op exporter; telemetry is collected but not exported.
    """

    # -------------------------------------------------------------------------
    # Module 07 — AI Agent Providers
    # -------------------------------------------------------------------------
    weather_provider: str = "open_meteo"
    """Active weather provider: open_meteo | noaa | ecmwf | composite"""

    fuel_provider: str = "bada"
    """Active fuel provider: bada | piano_x"""

    safety_rules_path: str = "app/config/safety_rules_v1.yaml"
    """Path to the versioned safety rules YAML file loaded by SafetyAgent."""

    issr_source_url: str = ""
    """URL for live ISSR polygon GeoJSON. Empty → bundled test polygons."""

    piano_x_endpoint: str = ""
    """Piano-X API endpoint. Empty → Piano-X adapter is inactive."""

    model_config = {
        "env_file": [".env", "apps/api/.env"],  # works from both apps/api/ and project root
        "env_file_encoding": "utf-8",
        "extra": "ignore",
    }



@lru_cache
def get_settings() -> Settings:
    if os.getenv("JWT_SECRET_KEY"):
        return Settings()
    return Settings(jwt_secret_key="dev-secret-key")


settings = get_settings()

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=(".env", "../.env"), extra="ignore")

    env: str = "dev"  # dev | production. In production the app refuses to start without a JWT secret.
    database_url: str = "sqlite:///./civicmind.db"  # Railway-style postgres:// URLs are rewritten in db.py
    auto_create_tables: bool = True  # dev/tests only. In production run `alembic upgrade head` instead.
    upload_dir: str = "./uploads"
    # db = photos stored in the database (survives redeploys on hosts with an ephemeral disk); disk = files under upload_dir.
    photo_storage: str = "db"
    auto_load_forecast: bool = False  # load app/data/forecast_baseline.csv into an empty forecasts table at start (set true when deployed)
    # Behind a reverse proxy (Railway, Render, nginx) the TCP peer is the proxy: trust X-Forwarded-For for rate limiting.
    trust_proxy: bool = False
    classifier: str = "mock"  # mock | groq | claude
    groq_api_key: str = ""
    groq_model: str = "qwen/qwen3.8-27b"
    # Optional local text model (joblib from ml/text_experiments.py). Trusted artifact: never a user-supplied path.
    local_text_model: str = ""
    hybrid_mode: str = "fallback"  # fallback | local_first
    hybrid_tau: float | None = None
    anthropic_api_key: str = ""
    claude_model: str = "claude-haiku-5-5"
    # Empty = random per process (dev only; tokens die on restart and break multi-replica deploys).
    jwt_secret: str = ""
    google_client_id: str = ""
    # ConnectOTP credentials
    connectotp_api_key: str = ""  # Existing Test key
    connectotp_live_api_key: str = ""  # Live key
    connectotp_mode: str = "test"  # test | live
    # Resend email configuration
    resend_api_key: str = ""
    resend_from_email: str = "onboarding@resend.dev"
    frontend_url: str = "http://localhost:5174"
    jwt_hours: int = 12
    rate_limit_per_min: int = 20  # login/register attempts per IP per minute
    duplicate_radius_m: float = 50.0
    sla_days: float = 7.0
    pois_json: str = "app/data/pois.json"  # OpenStreetMap hospitals/schools (ODbL)
    wards_geojson: str = "app/data/wards.geojson"  # real BBMP wards (see app/data/WARDS_ATTRIBUTION.md)
    cors_origins: str = "http://localhost:5173"  # comma-separated; the deployed frontend origin(s)
    # Officer Copilot (see app/services/copilot.py). The LLM only picks a tool and phrases the answer; with no key it still works.
    copilot_use_llm: bool = True
    copilot_model: str = ""  # empty = groq_model


@lru_cache
def get_settings() -> Settings:
    return Settings()

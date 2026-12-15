from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .config import get_settings
from .db import Base, SessionLocal, engine
from .routers import auth, citizen, copilot, officer


def create_app() -> FastAPI:
    settings = get_settings()
    if settings.env == "production":
        if not settings.jwt_secret or len(settings.jwt_secret) < 32:
            raise RuntimeError("ENV=production requires JWT_SECRET (at least 32 characters): a random secret per process logs everyone out on every restart")
        if settings.database_url.startswith("sqlite"):
            raise RuntimeError("ENV=production requires a Postgres DATABASE_URL: SQLite on an ephemeral disk loses all data on redeploy")
        if settings.auto_create_tables:
            raise RuntimeError(
                "ENV=production requires AUTO_CREATE_TABLES=false. "
                "Run database migrations with Alembic instead."
            )
    app = FastAPI(title="CivicMind Platform", version="0.2.0")
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[o.strip() for o in settings.cors_origins.split(",")],
        allow_methods=["*"],
        allow_headers=["*"],
    )
    if settings.auto_create_tables:
        Base.metadata.create_all(engine)

    if settings.auto_load_forecast:
        from .services.forecast_loader import ensure_loaded

        with SessionLocal() as db:
            ensure_loaded(db)

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.get("/health/ready")
    def ready():
        """Liveness plus a real database round-trip: point the uptime monitor here."""
        from sqlalchemy import text

        with engine.connect() as c:
            c.execute(text("select 1"))
        return {"status": "ready"}

    app.include_router(auth.router)
    app.include_router(citizen.router)
    app.include_router(officer.router)
    app.include_router(copilot.router)
    return app


app = create_app()

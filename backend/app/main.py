from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes import dashboard, tickets
from app.core.config import get_settings
from app.db import Base, engine
from app.schemas.ticket import Health
from app.models import ticket as ticket_model  # noqa: F401  (register model metadata)

settings = get_settings()


def create_app(include_testing: bool | None = None) -> FastAPI:
    app = FastAPI(title="SLA Tracking Dashboard API", version="0.2.0")
    testing_enabled = settings.is_test if include_testing is None else include_testing

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    Base.metadata.create_all(bind=engine)

    @app.get("/api/health", response_model=Health, tags=["health"])
    def health() -> Health:
        return Health()

    app.include_router(tickets.router)
    app.include_router(dashboard.router)

    if testing_enabled:
        from app.api.routes import testing

        app.include_router(testing.router)

    return app


app = create_app()

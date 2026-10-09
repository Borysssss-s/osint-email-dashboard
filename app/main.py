from fastapi import FastAPI

from app.api import emails, health
from app.core.config import settings


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, version=settings.app_version)
    app.include_router(health.router)
    app.include_router(emails.router)
    return app


app = create_app()
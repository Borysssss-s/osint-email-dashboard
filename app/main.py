from fastapi import FastAPI

from app.api import emails, export, health, passwords, stream, usernames
from app.core.config import settings


def create_app() -> FastAPI:
    app = FastAPI(title=settings.app_name, version=settings.app_version)
    app.include_router(health.router)
    app.include_router(emails.router)
    app.include_router(passwords.router)
    app.include_router(usernames.router)
    app.include_router(stream.router)
    app.include_router(export.router)
    return app


app = create_app()
from typing import Literal

from pydantic import BaseModel, Field


class PlatformRule(BaseModel):
    """Cómo comprobar un alias en una plataforma concreta."""

    name: str
    url_template: str = Field(..., description="Admite {username}.")
    found_status: list[int] = Field(default_factory=lambda: [200])
    not_found_status: list[int] = Field(default_factory=lambda: [404])
    not_found_text: str | None = Field(
        default=None,
        description="Si aparece en el cuerpo con un código 'found', se trata como no encontrado (soft 404).",
    )


class UsernameRequest(BaseModel):
    username: str = Field(..., min_length=1, max_length=64, examples=["octocat"])


class UsernameResult(BaseModel):
    platform: str
    status: Literal["found", "not_found", "unknown", "error"]
    url: str
    http_status: int | None = None
    detail: str | None = None


class UsernameResponse(BaseModel):
    username: str
    checked: int
    found: int
    results: list[UsernameResult]
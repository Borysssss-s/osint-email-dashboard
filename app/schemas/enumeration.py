from typing import Literal

from pydantic import BaseModel, Field


class SiteRule(BaseModel):
    """Regla de un sitio: cómo consultarlo y qué códigos HTTP significan cada cosa."""

    name: str
    url_template: str = Field(
        ..., description="Admite {email} (URL-encoded) y {email_md5}."
    )
    method: Literal["GET", "HEAD"] = "GET"
    found_status: list[int] = Field(default_factory=lambda: [200])
    not_found_status: list[int] = Field(default_factory=lambda: [404])


class SiteResult(BaseModel):
    site: str
    status: Literal["found", "not_found", "unknown", "error"]
    http_status: int | None = None
    detail: str | None = None


class EnumerationRequest(BaseModel):
    email: str = Field(..., min_length=3, max_length=254, examples=["usuario@example.com"])


class EnumerationResponse(BaseModel):
    email: str
    checked: int
    found: int
    results: list[SiteResult]
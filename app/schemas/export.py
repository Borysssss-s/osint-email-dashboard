from typing import Literal

from pydantic import BaseModel, ConfigDict, Field


class ReportRow(BaseModel):
    # extra="forbid": cualquier campo no declarado (por ejemplo, una contraseña) provoca 422.
    model_config = ConfigDict(extra="forbid")

    module: Literal["emails", "usernames", "passwords"]
    source: str = Field(..., min_length=1, max_length=64)
    status: Literal["found", "not_found", "unknown", "error", "exposed", "clean"]
    http_status: int | None = None
    count: int | None = None
    detail: str | None = Field(default=None, max_length=200)
    url: str | None = Field(default=None, max_length=500)


class ExportRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")

    format: Literal["json", "csv"]
    target: str | None = Field(default=None, max_length=254)
    rows: list[ReportRow] = Field(..., min_length=1, max_length=1000)
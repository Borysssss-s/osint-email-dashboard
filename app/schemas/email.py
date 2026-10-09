from pydantic import BaseModel, Field


class EmailValidationRequest(BaseModel):
    email: str = Field(
        ...,
        min_length=3,
        max_length=254,
        examples=["usuario@example.com"],
    )


class EmailValidationResponse(BaseModel):
    email: str
    syntax_valid: bool
    domain: str | None = None
    mx_valid: bool | None = None
    mx_hosts: list[str] = []
    message: str
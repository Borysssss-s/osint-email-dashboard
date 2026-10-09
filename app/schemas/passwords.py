from pydantic import BaseModel, Field


class PasswordCheckRequest(BaseModel):
    password: str = Field(..., min_length=1, max_length=256)


class PasswordCheckResponse(BaseModel):
    exposed: bool
    count: int
    sha1_prefix: str = Field(..., description="Único dato enviado a Pwned Passwords")
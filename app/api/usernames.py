from fastapi import APIRouter, HTTPException

from app.core.events import Event, event_bus
from app.schemas.username import UsernameRequest, UsernameResponse
from app.services.username_osint import (
    InvalidUsernameError,
    check_username,
    get_platforms,
    normalize_username,
)

router = APIRouter(prefix="/api/v1/usernames", tags=["usernames"])


@router.post("/check", response_model=UsernameResponse)
async def check(payload: UsernameRequest) -> UsernameResponse:
    try:
        username = normalize_username(payload.username)
    except InvalidUsernameError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    results = await check_username(username, get_platforms())
    found = sum(1 for r in results if r.status == "found")
    return UsernameResponse(
        username=username,
        checked=len(results),
        found=found,
        results=results,
    )
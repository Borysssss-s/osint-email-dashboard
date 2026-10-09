import httpx
from fastapi import APIRouter, HTTPException

from app.core.events import Event, event_bus
from app.schemas.passwords import PasswordCheckRequest, PasswordCheckResponse
from app.services.password_audit import check_password

router = APIRouter(prefix="/api/v1/passwords", tags=["filtraciones"])


@router.post("/check", response_model=PasswordCheckResponse)
async def check(payload: PasswordCheckRequest) -> PasswordCheckResponse:
    try:
        result = await check_password(payload.password)
    except httpx.HTTPError:
        event_bus.publish(
            Event(
                kind="error",
                message="comprobación de contraseña fallida: Pwned Passwords no responde",
                data={"module": "passwords"},
            )
        )
        raise HTTPException(
            status_code=502,
            detail="no se pudo consultar Pwned Passwords",
        )

    event_bus.publish(
        Event(
            kind="result",
            message="contraseña filtrada" if result.exposed else "contraseña no encontrada en filtraciones",
            data={"module": "passwords", "exposed": result.exposed, "count": result.count},
        )
    )

    return PasswordCheckResponse(
        exposed=result.exposed,
        count=result.count,
        sha1_prefix=result.prefix,
    )
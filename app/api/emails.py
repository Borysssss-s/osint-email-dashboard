from fastapi import APIRouter

from app.schemas.email import EmailValidationRequest, EmailValidationResponse
from app.services.email_validator import InvalidEmailError, check_mx, parse_email

router = APIRouter(prefix="/api/v1/emails", tags=["emails"])


@router.post("/validate", response_model=EmailValidationResponse)
async def validate_email(payload: EmailValidationRequest) -> EmailValidationResponse:
    try:
        _, domain = parse_email(payload.email)
    except InvalidEmailError as exc:
        # Fallo de sintaxis: no hacemos consultas de red.
        return EmailValidationResponse(
            email=payload.email,
            syntax_valid=False,
            message=str(exc),
        )

    mx = await check_mx(domain)
    return EmailValidationResponse(
        email=payload.email,
        syntax_valid=True,
        domain=domain,
        mx_valid=mx.has_mx,
        mx_hosts=mx.mx_hosts,
        message=mx.error or "el dominio acepta correo (registros MX)",
    )
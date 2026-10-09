from fastapi import APIRouter, HTTPException

from app.schemas.email import EmailValidationRequest, EmailValidationResponse
from app.schemas.enumeration import EnumerationRequest, EnumerationResponse
from app.services.email_validator import InvalidEmailError, check_mx, parse_email
from app.services.enumeration import enumerate_email
from app.services.site_catalog import get_sites

router = APIRouter(prefix="/api/v1/emails", tags=["emails"])


@router.post("/validate", response_model=EmailValidationResponse)
async def validate_email(payload: EmailValidationRequest) -> EmailValidationResponse:
    try:
        _, domain = parse_email(payload.email)
    except InvalidEmailError as exc:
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


@router.post("/enumerate", response_model=EnumerationResponse)
async def enumerate(payload: EnumerationRequest) -> EnumerationResponse:
    try:
        parse_email(payload.email)
    except InvalidEmailError as exc:
        raise HTTPException(status_code=422, detail=str(exc))

    results = await enumerate_email(payload.email, get_sites())
    found = sum(1 for r in results if r.status == "found")
    return EnumerationResponse(
        email=payload.email,
        checked=len(results),
        found=found,
        results=results,
    )
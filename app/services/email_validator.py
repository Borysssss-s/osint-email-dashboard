import re
from dataclasses import dataclass, field

import dns.asyncresolver
import dns.exception
import dns.resolver

# Parte local: átomos de caracteres permitidos separados por puntos simples.
# Dominio: etiquetas alfanuméricas con guiones, y un TLD de al menos 2 letras.
EMAIL_REGEX = re.compile(
    r"(?P<local>[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+(?:\.[A-Za-z0-9!#$%&'*+/=?^_`{|}~-]+)*)"
    r"@"
    r"(?P<domain>(?:[A-Za-z0-9](?:[A-Za-z0-9-]{0,61}[A-Za-z0-9])?\.)+[A-Za-z]{2,63})"
)

MAX_EMAIL_LENGTH = 254
MAX_LOCAL_LENGTH = 64


class InvalidEmailError(ValueError):
    """El correo no supera la validación de sintaxis."""


def parse_email(raw: str) -> tuple[str, str]:
    """Devuelve (parte_local, dominio) o lanza InvalidEmailError."""
    email = raw.strip()

    if len(email) > MAX_EMAIL_LENGTH:
        raise InvalidEmailError("el correo supera los 254 caracteres")

    match = EMAIL_REGEX.fullmatch(email)
    if match is None:
        raise InvalidEmailError("formato de correo inválido")

    local = match.group("local")
    if len(local) > MAX_LOCAL_LENGTH:
        raise InvalidEmailError("la parte local supera los 64 caracteres")

    # Los dominios no distinguen mayúsculas; la parte local, en la práctica, tampoco.
    return local, match.group("domain").lower()


@dataclass(frozen=True)
class MXResult:
    has_mx: bool
    mx_hosts: list[str] = field(default_factory=list)
    error: str | None = None


async def check_mx(domain: str, timeout: float = 5.0) -> MXResult:
    """Consulta los registros MX del dominio sin bloquear el event loop."""
    resolver = dns.asyncresolver.Resolver()
    resolver.lifetime = timeout

    try:
        answer = await resolver.resolve(domain, "MX")
    except dns.resolver.NXDOMAIN:
        return MXResult(has_mx=False, error="el dominio no existe")
    except dns.resolver.NoAnswer:
        return MXResult(has_mx=False, error="el dominio no tiene registros MX")
    except (dns.resolver.NoNameservers, dns.exception.Timeout) as exc:
        return MXResult(has_mx=False, error=f"error de consulta DNS: {type(exc).__name__}")

    hosts = sorted(str(record.exchange).rstrip(".") for record in answer)
    return MXResult(has_mx=True, mx_hosts=hosts)
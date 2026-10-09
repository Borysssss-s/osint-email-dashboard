import hashlib
from dataclasses import dataclass

import httpx

PWNED_RANGE_URL = "https://api.pwnedpasswords.com/range/{prefix}"
USER_AGENT = "osint-email-dashboard/0.1 (uso educativo)"


@dataclass(frozen=True)
class PasswordExposure:
    prefix: str
    count: int

    @property
    def exposed(self) -> bool:
        return self.count > 0


def sha1_split(password: str) -> tuple[str, str]:
    """Devuelve (prefijo de 5 caracteres, sufijo restante) del SHA-1 en mayúsculas."""
    digest = hashlib.sha1(password.encode("utf-8"), usedforsecurity=False).hexdigest().upper()
    return digest[:5], digest[5:]


def parse_range(body: str) -> dict[str, int]:
    """Convierte la respuesta 'SUFIJO:RECUENTO' en un diccionario."""
    hashes: dict[str, int] = {}
    for line in body.splitlines():
        if ":" not in line:
            continue
        suffix, count = line.strip().split(":", 1)
        hashes[suffix] = int(count)
    return hashes


async def check_password(
    password: str,
    transport: httpx.AsyncBaseTransport | None = None,
) -> PasswordExposure:
    prefix, suffix = sha1_split(password)
    headers = {"User-Agent": USER_AGENT, "Add-Padding": "true"}

    async with httpx.AsyncClient(
        timeout=10.0, headers=headers, transport=transport
    ) as client:
        response = await client.get(PWNED_RANGE_URL.format(prefix=prefix))
    response.raise_for_status()

    count = parse_range(response.text).get(suffix, 0)
    return PasswordExposure(prefix=prefix, count=count)
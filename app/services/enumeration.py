import asyncio
import hashlib
import random
from urllib.parse import quote

import httpx

from app.core.events import Event, event_bus
from app.schemas.enumeration import SiteResult, SiteRule

# Lista pequeña de cabeceras de navegadores comunes. Es cortesía, no evasión.
USER_AGENTS = [
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/605.1.15 (KHTML, like Gecko) Version/17.4 Safari/605.1.15",
    "Mozilla/5.0 (X11; Linux x86_64; rv:126.0) Gecko/20100101 Firefox/126.0",
]


def build_url(template: str, email: str) -> str:
    email_clean = email.strip().lower()
    email_md5 = hashlib.md5(email_clean.encode(), usedforsecurity=False).hexdigest()
    return template.replace("{email_md5}", email_md5).replace(
        "{email}", quote(email_clean, safe="")
    )


def classify(rule: SiteRule, status_code: int) -> str:
    if status_code in rule.found_status:
        return "found"
    if status_code in rule.not_found_status:
        return "not_found"
    return "unknown"


def _publish_site(result: SiteResult) -> None:
    # Sin el correo: el evento solo identifica el sitio y el resultado.
    event_bus.publish(
        Event(
            kind="result",
            message=f"{result.site}: {result.status}",
            data={
                "module": "emails",
                "site": result.site,
                "status": result.status,
                "http_status": result.http_status,
            },
        )
    )


async def check_site(
    client: httpx.AsyncClient,
    rule: SiteRule,
    email: str,
    semaphore: asyncio.Semaphore,
    min_delay: float,
    max_delay: float,
) -> SiteResult:
    url = build_url(rule.url_template, email)
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
    }

    async with semaphore:  # como máximo N comprobaciones a la vez
        await asyncio.sleep(random.uniform(min_delay, max_delay))  # retardo educado
        try:
            response = await client.request(rule.method, url, headers=headers)
        except httpx.TimeoutException:
            result = SiteResult(site=rule.name, status="error", detail="timeout")
        except httpx.HTTPError as exc:
            result = SiteResult(site=rule.name, status="error", detail=type(exc).__name__)
        else:
            result = SiteResult(
                site=rule.name,
                status=classify(rule, response.status_code),
                http_status=response.status_code,
            )

    _publish_site(result)
    return result


async def enumerate_email(
    email: str,
    sites: list[SiteRule],
    *,
    max_concurrency: int = 5,
    min_delay: float = 0.2,
    max_delay: float = 1.0,
    timeout: float = 10.0,
    transport: httpx.AsyncBaseTransport | None = None,
) -> list[SiteResult]:
    event_bus.publish(
        Event(kind="system", message=f"enumeración de correo iniciada ({len(sites)} sitios)")
    )

    semaphore = asyncio.Semaphore(max_concurrency)
    async with httpx.AsyncClient(
        timeout=timeout, follow_redirects=True, transport=transport
    ) as client:
        tasks = [
            check_site(client, rule, email, semaphore, min_delay, max_delay)
            for rule in sites
        ]
        results = list(await asyncio.gather(*tasks))

    found = sum(1 for r in results if r.status == "found")
    event_bus.publish(
        Event(
            kind="system",
            message=f"enumeración de correo terminada: {found} de {len(results)} encontrados",
            data={"module": "emails", "found": found, "checked": len(results)},
        )
    )
    return results
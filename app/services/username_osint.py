import asyncio
import json
import random
import re
from functools import lru_cache
from pathlib import Path
from urllib.parse import quote

import httpx

from app.core.events import Event, event_bus
from app.schemas.username import PlatformRule, UsernameResult
from app.services.enumeration import USER_AGENTS

PLATFORMS_FILE = Path(__file__).resolve().parents[2] / "data" / "platforms.json"

# Patrón permisivo pero seguro: nada de '/', '?', '#' ni '..' que alteren la URL.
USERNAME_RE = re.compile(r"[A-Za-z0-9._-]{1,39}")


class InvalidUsernameError(ValueError):
    """El alias no supera la validación."""


def normalize_username(raw: str) -> str:
    username = raw.strip().lstrip("@").lower()
    if not USERNAME_RE.fullmatch(username):
        raise InvalidUsernameError(
            "alias inválido: solo letras, números, puntos, guiones y guiones bajos (máximo 39)"
        )
    return username


def load_platforms(path: Path = PLATFORMS_FILE) -> list[PlatformRule]:
    raw = json.loads(path.read_text(encoding="utf-8"))
    return [PlatformRule.model_validate(item) for item in raw["platforms"]]


@lru_cache
def get_platforms() -> list[PlatformRule]:
    return load_platforms()


def build_profile_url(template: str, username: str) -> str:
    return template.replace("{username}", quote(username, safe=""))


def classify(rule: PlatformRule, status_code: int, body: str) -> str:
    if status_code in rule.found_status:
        # Soft 404: la página responde 200 pero su contenido indica que no existe.
        if rule.not_found_text and rule.not_found_text.lower() in body.lower():
            return "not_found"
        return "found"
    if status_code in rule.not_found_status:
        return "not_found"
    # Redirecciones, 429, 5xx...: no sabemos nada fiable.
    return "unknown"


def _publish_platform(result: UsernameResult) -> None:
    # Sin el alias: el evento solo identifica la plataforma y el resultado.
    event_bus.publish(
        Event(
            kind="result",
            message=f"{result.platform}: {result.status}",
            data={
                "module": "usernames",
                "platform": result.platform,
                "status": result.status,
                "http_status": result.http_status,
            },
        )
    )


async def check_platform(
    client: httpx.AsyncClient,
    rule: PlatformRule,
    username: str,
    semaphore: asyncio.Semaphore,
    min_delay: float,
    max_delay: float,
) -> UsernameResult:
    url = build_profile_url(rule.url_template, username)
    headers = {
        "User-Agent": random.choice(USER_AGENTS),
        "Accept": "text/html,application/xhtml+xml;q=0.9,*/*;q=0.8",
    }

    async with semaphore:
        await asyncio.sleep(random.uniform(min_delay, max_delay))
        try:
            response = await client.get(url, headers=headers)
        except httpx.TimeoutException:
            result = UsernameResult(platform=rule.name, url=url, status="error", detail="timeout")
        except httpx.HTTPError as exc:
            result = UsernameResult(
                platform=rule.name, url=url, status="error", detail=type(exc).__name__
            )
        else:
            result = UsernameResult(
                platform=rule.name,
                url=url,
                status=classify(rule, response.status_code, response.text),
                http_status=response.status_code,
            )

    _publish_platform(result)
    return result


async def check_username(
    username: str,
    platforms: list[PlatformRule],
    *,
    max_concurrency: int = 3,
    min_delay: float = 0.5,
    max_delay: float = 1.5,
    timeout: float = 10.0,
    transport: httpx.AsyncBaseTransport | None = None,
) -> list[UsernameResult]:
    event_bus.publish(
        Event(kind="system", message=f"búsqueda de alias iniciada ({len(platforms)} plataformas)")
    )

    semaphore = asyncio.Semaphore(max_concurrency)
    # follow_redirects=False: una redirección no se interpreta como existencia.
    async with httpx.AsyncClient(
        timeout=timeout, follow_redirects=False, transport=transport
    ) as client:
        tasks = [
            check_platform(client, rule, username, semaphore, min_delay, max_delay)
            for rule in platforms
        ]
        results = list(await asyncio.gather(*tasks))

    found = sum(1 for r in results if r.status == "found")
    event_bus.publish(
        Event(
            kind="system",
            message=f"búsqueda de alias terminada: {found} de {len(results)} encontrados",
            data={"module": "usernames", "found": found, "checked": len(results)},
        )
    )
    return results
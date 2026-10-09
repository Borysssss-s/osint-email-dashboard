import hashlib

import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.enumeration import SiteRule
from app.services.enumeration import build_url, enumerate_email


def make_transport(status_by_host: dict[str, int]) -> httpx.MockTransport:
    def handler(request: httpx.Request) -> httpx.Response:
        host = request.url.host
        if host == "timeout.test":
            raise httpx.ConnectTimeout("simulated timeout", request=request)
        return httpx.Response(status_by_host.get(host, 500))

    return httpx.MockTransport(handler)


def test_build_url_usa_md5_normalizado():
    url = build_url("https://x.test/{email_md5}.json", "  Test@Example.COM ")
    esperado = hashlib.md5(b"test@example.com").hexdigest()
    assert url == f"https://x.test/{esperado}.json"


def test_build_url_escapa_el_correo():
    url = build_url("https://x.test/?q={email}", "a+b@ejemplo.com")
    assert url == "https://x.test/?q=a%2Bb%40ejemplo.com"


@pytest.mark.asyncio
async def test_clasifica_resultados_por_codigo_http():
    sites = [
        SiteRule(name="existe", url_template="https://found.test/{email}"),
        SiteRule(name="no-existe", url_template="https://nf.test/{email}"),
        SiteRule(name="raro", url_template="https://odd.test/{email}"),
        SiteRule(name="timeout", url_template="https://timeout.test/{email}"),
    ]
    transport = make_transport({"found.test": 200, "nf.test": 404, "odd.test": 503})

    results = await enumerate_email(
        "a@b.com", sites, min_delay=0, max_delay=0, transport=transport
    )

    by_name = {r.site: r for r in results}
    assert by_name["existe"].status == "found"
    assert by_name["no-existe"].status == "not_found"
    assert by_name["raro"].status == "unknown"
    assert by_name["timeout"].status == "error"
    assert by_name["timeout"].detail == "timeout"


def test_endpoint_rechaza_formato_invalido_con_422():
    client = TestClient(create_app())

    response = client.post("/api/v1/emails/enumerate", json={"email": "no-es-correo"})

    assert response.status_code == 422
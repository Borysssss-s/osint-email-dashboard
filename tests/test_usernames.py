import httpx
import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.username import PlatformRule
from app.services.username_osint import (
    InvalidUsernameError,
    build_profile_url,
    check_username,
    classify,
    normalize_username,
)


def test_normaliza_alias():
    assert normalize_username("  @OctoCat ") == "octocat"


@pytest.mark.parametrize("alias", ["", "a/b", "../admin", "con espacio", "a" * 40, "a?b"])
def test_rechaza_alias_peligrosos_o_invalidos(alias):
    with pytest.raises(InvalidUsernameError):
        normalize_username(alias)


def test_build_profile_url_escapa_el_alias():
    url = build_profile_url("https://x.test/{username}", "user.name-1")
    assert url == "https://x.test/user.name-1"


def test_clasifica_por_codigo():
    rule = PlatformRule(name="p", url_template="https://x.test/{username}")
    assert classify(rule, 200, "") == "found"
    assert classify(rule, 404, "") == "not_found"
    assert classify(rule, 503, "") == "unknown"
    assert classify(rule, 301, "") == "unknown"


def test_detecta_soft_404_por_contenido():
    rule = PlatformRule(
        name="p",
        url_template="https://x.test/{username}",
        not_found_text="page doesn't exist",
    )
    assert classify(rule, 200, "<h1>Page doesn't exist</h1>") == "not_found"
    assert classify(rule, 200, "<h1>Perfil de usuario</h1>") == "found"


async def test_check_username_con_transporte_simulado():
    platforms = [
        PlatformRule(name="Existe", url_template="https://found.test/{username}"),
        PlatformRule(name="NoExiste", url_template="https://nf.test/{username}"),
        PlatformRule(
            name="SoftNoExiste",
            url_template="https://soft.test/{username}",
            not_found_text="page doesn't exist",
        ),
        PlatformRule(name="Timeout", url_template="https://timeout.test/{username}"),
    ]

    def handler(request: httpx.Request) -> httpx.Response:
        if request.url.host == "timeout.test":
            raise httpx.ConnectTimeout("simulated", request=request)
        if request.url.host == "found.test":
            return httpx.Response(200, text="perfil")
        if request.url.host == "soft.test":
            return httpx.Response(200, text="Page doesn't exist")
        return httpx.Response(404)

    results = await check_username(
        "octocat",
        platforms,
        min_delay=0,
        max_delay=0,
        transport=httpx.MockTransport(handler),
    )

    by_name = {r.platform: r for r in results}
    assert by_name["Existe"].status == "found"
    assert by_name["NoExiste"].status == "not_found"
    assert by_name["SoftNoExiste"].status == "not_found"
    assert by_name["Timeout"].status == "error"
    assert by_name["Timeout"].detail == "timeout"


def test_endpoint_rechaza_alias_peligroso_sin_consultar_red():
    client = TestClient(create_app())

    response = client.post("/api/v1/usernames/check", json={"username": "a/b"})

    assert response.status_code == 422
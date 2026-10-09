import httpx
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.password_audit import check_password, parse_range, sha1_split

# SHA-1 de "password" = 5BAA61E4C9B93F3F0682250B6CF8331B7EE68FD8
PREFIJO_PASSWORD = "5BAA6"
SUFIJO_PASSWORD = "1E4C9B93F3F0682250B6CF8331B7EE68FD8"
HASH_COMPLETO_PASSWORD = PREFIJO_PASSWORD + SUFIJO_PASSWORD


def test_endpoint_rechaza_contrasena_vacia_sin_consultar_red():
    client = TestClient(create_app())

    response = client.post("/api/v1/passwords/check", json={"password": ""})

    assert response.status_code == 422


def test_sha1_split_contrasena_conocida():
    assert sha1_split("password") == (PREFIJO_PASSWORD, SUFIJO_PASSWORD)


def test_parse_range_conserva_entradas_de_padding():
    body = f"{SUFIJO_PASSWORD}:3861493\r\nAAAA:0\r\n"
    assert parse_range(body) == {SUFIJO_PASSWORD: 3861493, "AAAA": 0}


async def test_detecta_contrasena_filtrada():
    def handler(request: httpx.Request) -> httpx.Response:
        # Solo debe viajar el prefijo SHA-1: ni el hash completo ni la contraseña.
        assert request.url.path == f"/range/{PREFIJO_PASSWORD}"
        assert request.url.query == b""
        assert HASH_COMPLETO_PASSWORD not in str(request.url)
        return httpx.Response(200, text=f"{SUFIJO_PASSWORD}:3861493\r\n")

    result = await check_password("password", transport=httpx.MockTransport(handler))

    assert result.exposed is True
    assert result.count == 3861493


async def test_ignora_padding_y_sufijos_ausentes():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, text="0000000000000000000000000000000000A:0\r\n")

    result = await check_password("password", transport=httpx.MockTransport(handler))

    assert result.exposed is False
    assert result.count == 0
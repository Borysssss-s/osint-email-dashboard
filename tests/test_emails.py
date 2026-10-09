import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from app.services.email_validator import InvalidEmailError, parse_email


@pytest.mark.parametrize(
    "correo",
    ["usuario@example.com", "nombre.apellido+tag@sub.dominio.es", "a@b.co"],
)
def test_formatos_validos(correo):
    _, domain = parse_email(correo)
    assert domain == correo.split("@")[1].lower()


@pytest.mark.parametrize(
    "correo",
    [
        "",
        "sin-arroba.com",
        "dos@@arroba.com",
        "punto..doble@ejemplo.com",
        "@sindominio.com",
        "usuario@dominio",
        "espacio dentro@ejemplo.com",
    ],
)
def test_formatos_invalidos(correo):
    with pytest.raises(InvalidEmailError):
        parse_email(correo)


def test_endpoint_rechaza_formato_sin_consultar_dns():
    client = TestClient(create_app())

    response = client.post("/api/v1/emails/validate", json={"email": "no-es-correo"})

    assert response.status_code == 200
    body = response.json()
    assert body["syntax_valid"] is False
    assert body["mx_valid"] is None
from fastapi.testclient import TestClient

from app.main import create_app


def test_422_no_devuelve_el_valor_enviado():
    client = TestClient(create_app())
    secreto = "MiClaveSecreta123"

    # 'password' no está permitido en ReportRow: provoca un 422.
    response = client.post(
        "/api/v1/export",
        json={
            "format": "json",
            "rows": [{
                "module": "passwords",
                "source": "Pwned Passwords",
                "status": "exposed",
                "password": secreto,
            }],
        },
    )

    assert response.status_code == 422
    assert secreto not in response.text
    assert "input" not in response.json()["detail"][0]
    assert "loc" in response.json()["detail"][0]
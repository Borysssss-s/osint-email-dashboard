from fastapi.testclient import TestClient

from app.main import create_app
from app.schemas.export import ReportRow
from app.services.export import mask_target, safe_cell, to_csv


def fila(**cambios) -> ReportRow:
    base = {"module": "usernames", "source": "GitHub", "status": "found", "http_status": 200}
    base.update(cambios)
    return ReportRow(**base)


def test_mask_target_oculta_parte_local():
    assert mask_target("usuario@ejemplo.com") == "u***@ejemplo.com"
    assert mask_target("octocat") == "octocat"
    assert mask_target(None) is None


def test_safe_cell_neutraliza_formulas():
    assert safe_cell("=HYPERLINK(1)") == "'=HYPERLINK(1)"
    assert safe_cell("normal") == "normal"
    assert safe_cell(5) == 5


def test_to_csv_incluye_cabecera_y_filas():
    out = to_csv([fila(), fila(source="GitLab", status="unknown", http_status=302)])

    lines = out.lstrip("\ufeff").splitlines()
    assert lines[0] == "module,source,status,http_status,count,detail,url"
    assert len(lines) == 3
    assert "GitLab" in lines[2]


def test_endpoint_csv_devuelve_descarga():
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/export",
        json={"format": "csv", "rows": [fila().model_dump()]},
    )

    assert response.status_code == 200
    assert "text/csv" in response.headers["content-type"]
    assert "attachment" in response.headers["content-disposition"]
    assert "GitHub" in response.text


def test_endpoint_json_enmascara_objetivo():
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/export",
        json={"format": "json", "target": "usuario@ejemplo.com", "rows": [fila().model_dump()]},
    )

    data = response.json()
    assert data["target"] == "u***@ejemplo.com"
    assert data["total"] == 1


def test_schema_rechaza_campos_no_declarados():
    client = TestClient(create_app())

    response = client.post(
        "/api/v1/export",
        json={
            "format": "json",
            "rows": [{
                "module": "passwords",
                "source": "Pwned Passwords",
                "status": "exposed",
                "password": "secreto",
            }],
        },
    )

    assert response.status_code == 422
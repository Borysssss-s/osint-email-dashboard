import csv
import io
import json
from datetime import datetime, timezone

from app.schemas.export import ReportRow

CSV_FIELDS = ["module", "source", "status", "http_status", "count", "detail", "url"]
DANGEROUS_PREFIXES = ("=", "+", "-", "@", "\t", "\r")


def mask_target(target: str | None) -> str | None:
    """Oculta la parte local de un correo: 'usuario@ejemplo.com' -> 'u***@ejemplo.com'."""
    if not target:
        return None
    if "@" in target:
        local, domain = target.rsplit("@", 1)
        return f"{local[:1]}***@{domain}"
    return target


def safe_cell(value):
    """Evita la inyección de fórmulas: Excel ejecutaría una celda que empieza por '='."""
    if isinstance(value, str) and value.startswith(DANGEROUS_PREFIXES):
        return "'" + value
    return value


def to_json(target: str | None, rows: list[ReportRow]) -> str:
    payload = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "target": mask_target(target),
        "total": len(rows),
        "rows": [row.model_dump() for row in rows],
    }
    return json.dumps(payload, ensure_ascii=False, indent=2)


def to_csv(rows: list[ReportRow]) -> str:
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=CSV_FIELDS)
    writer.writeheader()
    for row in rows:
        writer.writerow({key: safe_cell(value) for key, value in row.model_dump().items()})
    # BOM: sin él, Excel en Windows muestra mal las tildes.
    return "\ufeff" + buffer.getvalue()
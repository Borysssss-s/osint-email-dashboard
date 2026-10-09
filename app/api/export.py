from fastapi import APIRouter
from fastapi.responses import Response

from app.schemas.export import ExportRequest
from app.services.export import to_csv, to_json

router = APIRouter(prefix="/api/v1/export", tags=["export"])


@router.post("")
async def export_report(payload: ExportRequest) -> Response:
    if payload.format == "json":
        return Response(
            to_json(payload.target, payload.rows),
            media_type="application/json; charset=utf-8",
            headers={"Content-Disposition": 'attachment; filename="reporte.json"'},
        )

    return Response(
        to_csv(payload.rows),
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": 'attachment; filename="reporte.csv"'},
    )
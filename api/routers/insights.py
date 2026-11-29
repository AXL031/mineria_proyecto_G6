"""Consulta de reportes analíticos de cierre preparados offline."""

from fastapi import APIRouter, HTTPException

from bankshield.insights import INSIGHTS, catalog, read_insight

router = APIRouter(prefix="/insights", tags=["Insights"])


@router.get("")
def list_insights():
    """Catálogo de análisis disponibles y su fecha de generación."""
    return {"schema_version": 1, "insights": catalog()}


@router.get("/{name}")
def get_insight(name: str):
    if name not in INSIGHTS:
        raise HTTPException(404, "Análisis inexistente.")
    try:
        return read_insight(name)
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503, f"Reporte '{name}' ausente o incompatible; ejecutar scripts/build_insights.py.") from exc

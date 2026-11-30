"""Auditoría de la API y resumen de monitoreo/registro de modelos."""

from fastapi import APIRouter, HTTPException, Query

from bankshield.governance import read_audit
from bankshield.insights import read_insight

router = APIRouter(tags=["Monitoreo y auditoría"])


@router.get("/audit")
def audit_log(limit: int = Query(50, ge=1, le=500)):
    """Últimas llamadas registradas por la API (sin cuerpos ni datos personales)."""
    return read_audit(limit)


@router.get("/monitoring/status")
def monitoring_status():
    """Decisión de reentrenamiento y versión de cada modelo registrado."""
    try:
        drift = read_insight("drift")
        registry = read_insight("model_registry")
    except (OSError, ValueError, KeyError) as exc:
        raise HTTPException(503, "Monitoreo no preparado; ejecutar scripts/monitor_drift.py.") from exc
    return {"generated_at_utc": drift["generated_at_utc"], "decision": drift["paysim"]["decision"],
            "models": [{"module": m["module"], "model_id": m["model_id"], "modified_utc": m["modified_utc"]}
                       for m in registry["models"]]}

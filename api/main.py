"""Aplicación central FastAPI de BankShield Analytics."""

from datetime import datetime, timezone
import logging
import time
import uuid

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from api.routers.graphs import router as graphs_router
from api.routers.fraud import router as fraud_router
from api.routers.credit import router as credit_router
from api.routers.forecast import router as forecast_router
from api.routers.segments import router as segments_router
from api.routers.complaints import router as complaints_router
from api.routers.regression import router as regression_router
from api.routers.insights import router as insights_router
from api.routers.explain import router as explain_router
from api.routers.governance import router as governance_router
from bankshield.governance import write_audit

app = FastAPI(
    title="BankShield Analytics API",
    description=(
        "API analítica para detección de fraude, riesgo crediticio, "
        "análisis de grafos transaccionales, segmentación de cuentas, "
        "pronósticos y reclamos financieros."
    ),
    version="0.1.0",
)

# Permitir CORS para integración fluida con Streamlit o frontend externo
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Registrar routers de módulos
app.include_router(graphs_router, prefix="/api")
app.include_router(fraud_router, prefix="/api")
app.include_router(credit_router, prefix="/api")
app.include_router(forecast_router, prefix="/api")
app.include_router(segments_router, prefix="/api")
app.include_router(complaints_router, prefix="/api")
app.include_router(regression_router, prefix="/api")
app.include_router(insights_router, prefix="/api")
app.include_router(explain_router, prefix="/api")
app.include_router(governance_router, prefix="/api")

audit_logger = logging.getLogger("bankshield.audit")


@app.middleware("http")
async def audit_requests(request, call_next):
    """Registra cada llamada a /api (sin cuerpos ni IP) para auditoría y monitoreo."""
    started = time.perf_counter()
    request_id = request.headers.get("X-Request-ID") or uuid.uuid4().hex[:16]
    response = await call_next(request)
    if request.url.path.startswith("/api"):
        route = getattr(request.scope.get("route"), "path", None)
        route = request.url.path if route is None else (route if route.startswith("/api") else "/api" + route)
        event = {"timestamp_utc": datetime.now(timezone.utc).isoformat(), "request_id": request_id,
                 "method": request.method, "route": route, "status": response.status_code,
                 "duration_ms": round((time.perf_counter() - started) * 1000, 2)}
        try:
            write_audit(event)
        except OSError:
            audit_logger.warning("No se pudo escribir el registro de auditoría")
        audit_logger.info("%s %s %s %.1fms", event["method"], route, event["status"], event["duration_ms"])
    response.headers["X-Request-ID"] = request_id
    return response


@app.exception_handler(RequestValidationError)
async def validation_error(request, exc):
    # No devolver valores de entrada: NaN/Infinity tampoco se serializan en JSON.
    return JSONResponse(status_code=422, content={
        "detail": [{key: error[key] for key in ("type", "loc", "msg")}
                   for error in exc.errors()]
    })


@app.get("/", tags=["Health"])
def health_check():
    """Endpoint de estado del servicio."""
    return {
        "status": "online",
        "service": "BankShield Analytics API",
        "version": "0.1.0",
        "modules": ["graphs", "fraud", "credit", "forecast", "segments", "complaints", "regression",
                    "insights", "explain", "monitoring"],
        "capabilities": ["association_mining", "graph_comparison", "numeric_regression", "algorithm_comparison",
                         "customer_value", "communities", "topic_modeling", "explainability", "drift_monitoring", "audit"],
        "regression_status": "consultar /api/regression/model",
        "association_mining_status": "consultar /api/fraud/associations",
        "insights_status": "consultar /api/insights",
        "monitoring_status": "consultar /api/monitoring/status",
        "graph_comparison_status": "consultar /api/graphs/evaluation?limit=10000",
        "fraud_model_status": "consultar /api/fraud/model",
        "credit_model_status": "consultar /api/credit/model",
        "forecast_status": "consultar /api/forecast/projection",
        "segments_status": "consultar /api/segments/summary",
        "complaints_status": "consultar /api/complaints/model",
    }

"""Reportes analíticos complementarios ("insights") generados offline.

Cada análisis de cierre (comparación de algoritmos de asociación, valor de
cliente y clustering, comunidades, tópicos, ingeniería de características,
comparación de modelos, explicabilidad, deriva y registro de modelos) escribe un
JSON estricto en ``artifacts/reports/insights/<nombre>.json``. La API solo lee
estos archivos: ninguna consulta HTTP entrena modelos ni recorre los datos
completos.
"""

from datetime import datetime, timezone
import json
import math
import os
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
SCHEMA_VERSION = 1

INSIGHTS = {
    "associations_comparison": "Apriori, FP-Growth y ECLAT sobre las mismas cestas de train.",
    "customer_value": "RFM, LRFM, CLV, ABC/XYZ y comparación de cuatro algoritmos de clustering.",
    "graph_communities": "Comunidades de la red de transacciones y de la red de categorías de reclamos.",
    "text_topics": "Tópicos NMF/LDA, términos relacionados y rasgos de las narrativas de reclamos.",
    "feature_engineering": "Calidad, colinealidad, selección, PCA/LDA/QDA, outliers, escalado, codificación y balanceo.",
    "model_comparison": "Clasificadores y regresores evaluados con la misma partición.",
    "explainability": "Importancia por permutación, valores SHAP y explicaciones LIME.",
    "drift": "Deriva de datos (PSI y Kolmogorov-Smirnov) y desempeño por periodo.",
    "model_registry": "Inventario versionado de modelos y reportes con huellas SHA-256.",
}


def insights_dir():
    return Path(os.environ.get("BANKSHIELD_INSIGHTS_DIR", ROOT / "artifacts/reports/insights"))


def insight_path(name):
    if name not in INSIGHTS:
        raise KeyError(name)
    return insights_dir() / f"{name}.json"


def clean(value):
    """Convierte tipos de NumPy/pandas y reemplaza valores no finitos por ``None``."""
    if isinstance(value, dict):
        return {str(key): clean(item) for key, item in value.items()}
    if isinstance(value, (list, tuple, set)):
        return [clean(item) for item in value]
    if hasattr(value, "item") and not isinstance(value, (str, bytes)):
        try:
            value = value.item()
        except (ValueError, AttributeError):
            pass
    if isinstance(value, float) and not math.isfinite(value):
        return None
    return value


def write_insight(name, payload, sources=()):
    """Escribe el reporte con metadatos comunes y JSON estricto (sin NaN)."""
    path = insight_path(name)
    report = {"schema_version": SCHEMA_VERSION, "name": name, "description": INSIGHTS[name],
              "generated_at_utc": datetime.now(timezone.utc).isoformat(), **clean(payload)}
    try:
        from bankshield.analytics_contract import provenance
        report.update(clean(provenance([Path(source) for source in sources])))
    except Exception:  # la procedencia es informativa; no debe impedir escribir el reporte
        report["provenance_error"] = "No se pudo calcular la procedencia del código."
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_text(json.dumps(report, ensure_ascii=False, indent=2, allow_nan=False), encoding="utf-8")
    temporary.replace(path)
    return path


def read_insight(name):
    path = insight_path(name)

    def invalid(value):
        raise ValueError(f"JSON no finito: {value}")

    report = json.loads(path.read_text(encoding="utf-8"), parse_constant=invalid)
    if report.get("schema_version") != SCHEMA_VERSION or report.get("name") != name:
        raise ValueError("Reporte incompatible")
    return report


def catalog():
    items = []
    for name, description in INSIGHTS.items():
        path = insight_path(name)
        entry = {"name": name, "description": description, "available": path.is_file()}
        if entry["available"]:
            try:
                entry["generated_at_utc"] = read_insight(name).get("generated_at_utc")
            except (OSError, ValueError):
                entry["available"] = False
        items.append(entry)
    return items

"""Monitoreo y gobierno de modelos: deriva de datos, desempeño por periodo,
registro versionado de artefactos y auditoría de la API.

Flujo propuesto (sección 17): datos nuevos -> pipeline -> modelo -> predicción ->
monitoreo -> ¿deriva? -> reentrenamiento -> nueva versión. Este módulo cubre
las piezas medibles offline: PSI/KS por variable y periodo, métricas del modelo
de fraude por día simulado, inventario de modelos con huellas SHA-256 y lectura
del registro de auditoría que escribe la API.
"""

from collections import Counter
from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
PSI_STABLE, PSI_SIGNIFICANT = 0.10, 0.25


# ---------------------------------------------------------------------------
# Deriva
# ---------------------------------------------------------------------------

def psi_numeric(expected, actual, bins=10, eps=1e-6):
    expected, actual = np.asarray(expected, float), np.asarray(actual, float)
    edges = np.unique(np.quantile(expected, np.linspace(0, 1, bins + 1)))
    edges[0], edges[-1] = -np.inf, np.inf
    e = np.histogram(expected, edges)[0] / max(len(expected), 1)
    a = np.histogram(actual, edges)[0] / max(len(actual), 1)
    e, a = np.clip(e, eps, None), np.clip(a, eps, None)
    return float(np.sum((a - e) * np.log(a / e)))


def psi_categorical(expected, actual, eps=1e-6):
    categories = sorted(set(expected) | set(actual))
    e_counts, a_counts = Counter(expected), Counter(actual)
    e = np.array([e_counts[c] for c in categories], float) / max(len(expected), 1)
    a = np.array([a_counts[c] for c in categories], float) / max(len(actual), 1)
    e, a = np.clip(e, eps, None), np.clip(a, eps, None)
    return float(np.sum((a - e) * np.log(a / e)))


def drift_level(psi):
    if psi is None:
        return "sin_datos"
    return "estable" if psi < PSI_STABLE else ("moderada" if psi < PSI_SIGNIFICANT else "significativa")


def compare_frames(reference, current, numeric, categorical, sample=200_000, seed=42):
    from scipy.stats import ks_2samp  # import diferido: la API no lo necesita al arrancar
    rng = np.random.default_rng(seed)

    def take(frame):
        return frame if len(frame) <= sample else frame.iloc[rng.choice(len(frame), sample, replace=False)]

    reference, current = take(reference), take(current)
    rows = []
    for column in numeric:
        psi = psi_numeric(reference[column], current[column])
        ks = ks_2samp(reference[column], current[column])
        rows.append({"feature": column, "kind": "numérica", "psi": psi, "level": drift_level(psi),
                     "ks_statistic": float(ks.statistic), "ks_pvalue": float(ks.pvalue),
                     "reference_median": float(reference[column].median()), "current_median": float(current[column].median())})
    for column in categorical:
        psi = psi_categorical(reference[column].astype(str), current[column].astype(str))
        rows.append({"feature": column, "kind": "categórica", "psi": psi, "level": drift_level(psi),
                     "reference_share": reference[column].astype(str).value_counts(normalize=True).round(4).to_dict(),
                     "current_share": current[column].astype(str).value_counts(normalize=True).round(4).to_dict()})
    return rows


def window_psi(reference, frame, column, window, kind="numeric"):
    timeline = []
    for key, part in frame.groupby(window):
        if len(part) < 50:
            continue
        value = (psi_numeric(reference[column], part[column]) if kind == "numeric"
                 else psi_categorical(reference[column].astype(str), part[column].astype(str)))
        timeline.append({"window": int(key) if np.issubdtype(type(key), np.integer) or isinstance(key, (int, np.integer)) else str(key),
                         "rows": int(len(part)), "psi": value, "level": drift_level(value)})
    return timeline


def retraining_decision(rows, performance=None, max_drop=0.20):
    reasons = [f"{r['feature']}: PSI {r['psi']:.3f} ({r['level']})" for r in rows if r["level"] == "significativa"]
    if performance:
        reference, latest = performance.get("reference"), performance.get("latest")
        if reference and latest is not None and reference > 0 and (reference - latest) / reference > max_drop:
            reasons.append(f"Desempeño cae {100 * (reference - latest) / reference:.1f}% (> {100 * max_drop:.0f}%)")
    return {"retrain_recommended": bool(reasons), "reasons": reasons,
            "policy": f"Reentrenar si alguna variable supera PSI {PSI_SIGNIFICANT} o la métrica cae más de {int(max_drop * 100)}%."}


# ---------------------------------------------------------------------------
# Registro de modelos
# ---------------------------------------------------------------------------

def sha256(path, chunk=1 << 20):
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        for block in iter(lambda: handle.read(chunk), b""):
            digest.update(block)
    return digest.hexdigest()


def _summary(metrics):
    keys = ("selected_model", "main_model", "threshold", "model_id", "generated_at_utc", "created_at_utc", "schema_version")
    out = {key: metrics[key] for key in keys if key in metrics and not isinstance(metrics[key], (dict, list))}
    test = metrics.get("test") if isinstance(metrics.get("test"), dict) else None
    if test:
        out["test_metrics"] = {k: v for k, v in test.items() if isinstance(v, (int, float)) and not isinstance(v, bool)}
    return out


def model_registry(models_dir):
    models_dir = Path(models_dir)
    entries = []
    for model in sorted(models_dir.rglob("*.joblib")):
        stat = model.stat()
        metrics_path = model.with_name("metrics.json")
        metrics = {}
        if metrics_path.is_file():
            try:
                metrics = _summary(json.loads(metrics_path.read_text(encoding="utf-8")))
            except (OSError, ValueError):
                metrics = {"error": "metrics.json ilegible"}
        entries.append({"module": model.parent.name, "artifact": str(model.relative_to(models_dir.parent.parent)).replace("\\", "/"),
                        "model_id": sha256(model), "bytes": stat.st_size,
                        "modified_utc": datetime.fromtimestamp(stat.st_mtime, timezone.utc).isoformat(),
                        "metrics": metrics})
    reports = []
    for report in sorted(models_dir.rglob("*.json")):
        if report.name == "metrics.json":
            continue
        reports.append({"artifact": str(report.relative_to(models_dir.parent.parent)).replace("\\", "/"),
                        "sha256": sha256(report), "bytes": report.stat().st_size})
    return {"models": entries, "reports": reports,
            "versioning": "model_id = SHA-256 del archivo; cualquier reentrenamiento produce una versión nueva y trazable."}


# ---------------------------------------------------------------------------
# Auditoría
# ---------------------------------------------------------------------------

def audit_path():
    return Path(os.environ.get("BANKSHIELD_AUDIT_LOG", ROOT / "artifacts/logs/audit.jsonl"))


def audit_enabled():
    return os.environ.get("BANKSHIELD_AUDIT_LOG", "").lower() not in ("off", "0", "false")


def write_audit(event):
    if not audit_enabled():
        return
    path = audit_path()
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(event, ensure_ascii=False) + "\n")


def read_audit(limit=100):
    path = audit_path()
    if not path.is_file():
        return {"events": [], "total": 0, "by_path": {}, "by_status": {}}
    lines = path.read_text(encoding="utf-8").splitlines()
    events = []
    for line in lines[-5000:]:
        try:
            events.append(json.loads(line))
        except ValueError:
            continue
    by_path = Counter(event.get("route", event.get("path")) for event in events)
    by_status = Counter(str(event.get("status")) for event in events)
    durations = [event["duration_ms"] for event in events if isinstance(event.get("duration_ms"), (int, float))]
    return {"total": len(lines), "events": events[-limit:][::-1], "by_path": dict(by_path.most_common(20)),
            "by_status": dict(by_status), "p95_duration_ms": float(np.percentile(durations, 95)) if durations else None,
            "fields": ["timestamp_utc", "request_id", "method", "route", "status", "duration_ms"],
            "privacy": "No se registran cuerpos de solicitud, IP ni datos personales."}

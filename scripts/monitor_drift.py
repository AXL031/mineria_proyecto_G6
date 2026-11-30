"""Monitoreo de deriva (PSI/KS), desempeño por periodo y decisión de reentrenamiento.

- PaySim (D1): referencia = train; se comparan validation, test y stress, y el
  PSI diario del monto dentro de test/stress.
- Fraude: PR-AUC y recall del modelo vigente por día simulado.
- Reclamos: cambio de la mezcla de productos por año frente al primer año.
También regenera el registro versionado de modelos.

Uso:
    python scripts/monitor_drift.py
"""

import argparse
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, recall_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.governance import (compare_frames, model_registry, psi_categorical, drift_level,
                                   retraining_decision, window_psi)
from bankshield.insights import write_insight

NUMERIC = ["amount", "oldbalanceOrg"]
CATEGORICAL = ["type"]


def fraud_performance(model_path, frame, seed):
    from bankshield.services.fraud import FraudScorer
    from bankshield.services.explain import fraud_predict
    scorer = FraudScorer(model_path)
    predict = fraud_predict(scorer)
    rows = []
    for day, part in frame.groupby("day"):
        negatives = part[part.isFraud == 0]
        sample = pd.concat([negatives.sample(n=min(len(negatives), 30_000), random_state=seed), part[part.isFraud == 1]])
        weight = np.where(sample.isFraud == 1, 1.0, len(negatives) / max(min(len(negatives), 30_000), 1))
        scores = predict(sample)
        frauds = int(sample.isFraud.sum())
        rows.append({"day": int(day), "rows": int(len(part)), "frauds": frauds,
                     "pr_auc": float(average_precision_score(sample.isFraud, scores, sample_weight=weight)) if frauds else None,
                     "recall": float(recall_score(sample.isFraud, scores >= scorer.threshold)) if frauds else None,
                     "alert_rate": float(np.average(scores >= scorer.threshold, weights=weight))})
    return {"model_id": scorer.model_id, "threshold": scorer.threshold, "by_day": rows}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--d1", type=Path, default=ROOT / "data/gold/analytics/transactions.parquet")
    parser.add_argument("--complaints", type=Path, default=ROOT / "data/silver/complaints/complaints.parquet")
    parser.add_argument("--fraud-model", type=Path, default=ROOT / "artifacts/models/fraud-silver/model.joblib")
    parser.add_argument("--models-dir", type=Path, default=ROOT / "artifacts/models")
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    started = time.perf_counter()
    payload = {}
    try:
        d1 = pd.read_parquet(args.d1, columns=["step", "type", "amount", "oldbalanceOrg", "isFraud", "partition"])
    except (OSError, ValueError) as exc:
        parser.exit(1, f"D1 no disponible: {exc}\n")
    d1["day"] = (d1.step - 1) // 24 + 1
    reference = d1[d1.partition == "train"]
    by_partition = {name: compare_frames(reference, d1[d1.partition == name], NUMERIC, CATEGORICAL, seed=args.seed)
                    for name in ("validation", "test", "stress")}
    recent = d1[d1.partition.isin(["test", "stress"])]
    sample = reference.sample(n=min(len(reference), 200_000), random_state=args.seed)
    timeline = {"amount": window_psi(sample, recent, "amount", "day"),
                "type": window_psi(sample, recent, "type", "day", kind="categorical")}
    performance = None
    try:
        performance = fraud_performance(args.fraud_model, recent, args.seed)
        valid = [row["pr_auc"] for row in performance["by_day"] if row["pr_auc"] is not None]
        performance["reference"] = float(np.median(valid[:-1])) if len(valid) > 1 else None
        performance["latest"] = valid[-1] if valid else None
    except (OSError, ValueError, KeyError) as exc:
        performance = {"error": f"Modelo de fraude no disponible: {exc}"}
    payload["paysim"] = {"reference": "train (steps 1-323)", "partitions": by_partition, "daily_psi": timeline,
                         "fraud_performance": performance,
                         "decision": retraining_decision(by_partition["stress"],
                                                         performance if "by_day" in (performance or {}) else None),
                         "decision_without_stress": retraining_decision(by_partition["test"])}
    try:
        complaints = pd.read_parquet(args.complaints, columns=["date_received", "product"])
        complaints["year"] = pd.to_datetime(complaints.date_received).dt.year
        first = int(complaints.year.min())
        base = complaints[complaints.year == first]["product"]
        payload["complaints"] = {"reference_year": first, "feature": "product", "by_year": [
            {"year": int(year), "rows": int(len(part)), "psi": psi_categorical(base, part["product"]),
             "level": drift_level(psi_categorical(base, part["product"]))}
            for year, part in complaints.groupby("year") if len(part) >= 100]}
    except (OSError, ValueError, KeyError) as exc:
        payload["complaints"] = {"error": f"Reclamos no disponibles: {exc}"}
    payload["thresholds"] = {"psi_stable": "< 0.10", "psi_moderate": "0.10 - 0.25", "psi_significant": ">= 0.25"}
    payload["operation"] = ["Datos nuevos", "Pipeline (Bronze -> Silver -> Gold)", "Modelo versionado (model_id)",
                            "Predicción vía API", "Monitoreo (este reporte + auditoría)", "¿Deriva o caída de desempeño?",
                            "Reentrenamiento (scripts/retrain_pipeline.py)", "Nueva versión registrada"]
    payload["duration_seconds"] = time.perf_counter() - started
    payload["limitations"] = ["PaySim es una simulación: el tramo stress (719-743) es un cambio conocido del simulador.",
                              "El PSI depende de los cortes de train; la decisión es una regla fijada, no una prueba estadística."]
    write_insight("drift", payload, sources=[ROOT / "src/bankshield/governance.py", Path(__file__)])
    write_insight("model_registry", model_registry(args.models_dir), sources=[ROOT / "src/bankshield/governance.py"])
    decision = payload["paysim"]["decision"]
    print(f"Reentrenar: {decision['retrain_recommended']} ({'; '.join(decision['reasons']) or 'sin alertas'})")


if __name__ == "__main__":
    main()

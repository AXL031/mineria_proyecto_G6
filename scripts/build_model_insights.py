"""Preparación, ingeniería de características y comparación de modelos (crédito y D1).

Genera dos reportes:
- ``feature_engineering``: calidad del Bronze, nuevas variables, colinealidad/VIF,
  selección por importancia, PCA/LDA/QDA, outliers IQR/Z-score, escalamiento,
  codificación y balanceo (undersampling, oversampling, SMOTE, ADASYN).
- ``model_comparison``: clasificadores (crédito) y regresores (monto en D1).

Uso:
    python scripts/build_model_insights.py
"""

import argparse
from pathlib import Path
import sys
import time

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.insights import read_insight, write_insight
from bankshield.models import feature_lab as lab

SOURCES = [ROOT / "src/bankshield/models/feature_lab.py"]


PARTS = ("features", "classification", "regression")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bronze", type=Path, default=ROOT / "data/bronze/credit/credit_risk_dataset.csv")
    parser.add_argument("--silver", type=Path, default=ROOT / "data/silver/credit/credit.parquet")
    parser.add_argument("--d1", type=Path, default=ROOT / "data/gold/analytics/transactions.parquet")
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--part", action="append", choices=PARTS,
                        help="Partes a recalcular (por defecto todas); las demás se conservan del reporte previo.")
    parser.add_argument("--skip-regression", action="store_true")
    args = parser.parse_args()
    parts = set(args.part or PARTS)
    if args.skip_regression:
        parts.discard("regression")
    started = time.perf_counter()
    try:
        raw = pd.read_csv(args.bronze)
        silver = lab.add_features(pd.read_parquet(args.silver))
    except (OSError, ValueError) as exc:
        parser.exit(1, f"No se pudieron leer los datos de crédito: {exc}\n")
    train, test = lab.split(silver, args.seed)
    numeric, categorical = lab.NUMERIC, lab.CATEGORICAL
    engineered = numeric + lab.ENGINEERED
    collinear = lab.collinearity(train, engineered)
    reduced = [c for c in engineered if c not in collinear["dropped"]]
    if "features" in parts:
        feature_report = {
            "source": {"bronze": args.bronze.name, "silver": args.silver.name, "rows_silver": int(len(silver)),
                       "train_rows": int(len(train)), "test_rows": int(len(test)),
                       "positive_rate_train": float(train[lab.TARGET].mean()), "split": "estratificado 75/25, semilla fija"},
            "quality_bronze": lab.data_quality(raw),
            "new_features": {"log_income": "log(1 + ingreso)", "log_loan_amnt": "log(1 + monto del préstamo)",
                             "emp_to_age": "antigüedad laboral / edad", "history_to_age": "historial crediticio / edad",
                             "rate_x_percent_income": "tasa x proporción del ingreso comprometida"},
            "integration": "Se integran Bronze (calidad) y Silver (modelado) por row_id; no se enlazan fuentes de dominios distintos.",
            "formatting": "Tipos numéricos float64, categorías validadas contra el contrato y fechas no aplican.",
            "collinearity": collinear,
            "selection": lab.importance_selection(train, test, reduced, categorical, args.seed),
            "dimensionality": lab.dimensionality(train, test, reduced, categorical),
            "outliers": lab.outlier_treatment(train, test, reduced, categorical),
            "scaling_encoding": lab.scaling_and_encoding(train, test, reduced, categorical),
            "balancing": lab.balancing(train, test, reduced, categorical, args.seed),
            "limitations": [
                "Incluye loan_grade y loan_int_rate (las fija el prestamista) para ilustrar técnicas; el modelo de "
                "producción de crédito usa solo variables de la solicitud.",
                "Métricas en un único test estratificado; diferencias pequeñas pueden no ser significativas."],
        }
        write_insight("feature_engineering", feature_report, sources=[*SOURCES, Path(__file__)])
        print(f"Ingeniería de características lista; colinealidad elimina {collinear['dropped']}")
    try:
        comparison = read_insight("model_comparison")
        for key in ("schema_version", "name", "description", "generated_at_utc", "git", "versions", "code_sha256"):
            comparison.pop(key, None)
    except (OSError, ValueError, KeyError):
        comparison = {}
    if "classification" in parts:
        comparison["classification"] = {"task": "Impago (loan_status) en crédito", "features": reduced + categorical,
                                        **lab.compare_classifiers(train, test, reduced, categorical, args.seed)}
    if "regression" in parts:
        try:
            d1 = pd.read_parquet(args.d1, columns=["step", "type", "amount", "oldbalanceOrg", "partition"])
            comparison["regression"] = {"task": "Monto de la operación en D1 (PaySim)", **lab.compare_regressors(d1, args.seed)}
        except (OSError, ValueError) as exc:
            comparison["regression"] = {"error": f"D1 no disponible: {exc}"}
    if parts & {"classification", "regression"}:
        comparison["limitations"] = ["Las métricas de crédito y PaySim no son comparables entre sí.",
                                     "La selección se hace por validación cruzada en train; test solo confirma."]
        comparison["duration_seconds"] = time.perf_counter() - started
        write_insight("model_comparison", comparison, sources=[*SOURCES, Path(__file__)])
    if "models" in comparison.get("classification", {}):
        print(f"Clasificador elegido por CV: {comparison['classification']['selected_by_cv']}")
        for name, value in comparison["classification"]["models"].items():
            print(f"  {name:24s} CV AUC {value['cv_roc_auc_mean']:.4f} | test AUC {value['roc_auc']:.4f}")
    if "models" in comparison.get("regression", {}):
        for name, value in comparison["regression"]["models"].items():
            print(f"  {name:28s} MAE {value['mae']:.1f} R2 {value['r2']:.4f}")


if __name__ == "__main__":
    main()

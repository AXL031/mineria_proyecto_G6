"""Explicabilidad global y local de los modelos de fraude y crédito.

Calcula importancia por permutación, SHAP global (media |SHAP|), ejemplos
locales SHAP/LIME y guarda los fondos de referencia que usa la API
(``POST /api/explain/fraud`` y ``POST /api/explain/credit``).

Uso:
    python scripts/build_explainability.py
"""

import argparse
from pathlib import Path
import sys
import time

import numpy as np
import pandas as pd
from sklearn.metrics import average_precision_score, roc_auc_score

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.explain import explain_instance, global_shap, permutation_importance_frame
from bankshield.insights import write_insight
from bankshield.services.credit import CreditScorer
from bankshield.services.explain import (CREDIT_INPUTS, FRAUD_INPUTS, as_records, credit_predict, fraud_predict)
from bankshield.services.fraud import FraudScorer


def fraud_section(model_path, d1_path, seed, background_rows, global_rows):
    scorer = FraudScorer(model_path)
    predict = fraud_predict(scorer)
    frame = pd.read_parquet(d1_path, columns=["type", "amount", "oldbalanceOrg", "isFraud", "partition"])
    train = frame[frame.partition == "train"]
    test = frame[frame.partition == "test"]
    background = train.sample(n=background_rows, random_state=seed)[FRAUD_INPUTS].reset_index(drop=True)
    frauds = test[test.isFraud == 1]
    negatives = test[test.isFraud == 0]
    evaluation = pd.concat([negatives.sample(n=min(len(negatives), 20_000), random_state=seed),
                            frauds.sample(n=min(len(frauds), 2_000), random_state=seed)], ignore_index=True)
    permutation = permutation_importance_frame(predict, evaluation[FRAUD_INPUTS], evaluation.isFraud.to_numpy(),
                                               average_precision_score, repeats=3, seed=seed)
    instances = pd.concat([negatives.sample(n=min(len(negatives), global_rows // 2), random_state=seed),
                           frauds.sample(n=min(len(frauds), global_rows // 2), random_state=seed)], ignore_index=True)
    shap_global = global_shap(predict, instances[FRAUD_INPUTS], background)
    scores = predict(instances[FRAUD_INPUTS])
    examples = []
    for label, index in (("Score más alto (fraude real)", int(np.argmax(np.where(instances.isFraud == 1, scores, -1)))),
                         ("Score más bajo", int(np.argmin(scores)))):
        explanation = explain_instance(predict, instances.loc[[index], FRAUD_INPUTS], background, scorer.threshold)
        examples.append({"case": label, "input": as_records(instances.loc[[index], FRAUD_INPUTS])[0],
                         "actual_fraud": int(instances.isFraud.iloc[index]), **explanation})
    return {"model_id": scorer.model_id, "threshold": scorer.threshold, "inputs": FRAUD_INPUTS,
            "permutation_importance": {**permutation, "metric": "PR-AUC (average precision)",
                                       "sample": {"rows": int(len(evaluation)), "frauds": int(evaluation.isFraud.sum())}},
            "global_shap": shap_global, "examples": examples}, as_records(background)


def credit_section(model_path, silver_path, seed, background_rows, global_rows):
    scorer = CreditScorer(model_path)
    predict = credit_predict(scorer)
    frame = pd.read_parquet(silver_path)
    frame = frame.sample(frac=1.0, random_state=seed).reset_index(drop=True)
    background = frame.head(background_rows)[CREDIT_INPUTS].reset_index(drop=True)
    evaluation = frame.iloc[background_rows:].head(6_000).reset_index(drop=True)
    permutation = permutation_importance_frame(predict, evaluation[CREDIT_INPUTS], evaluation.loan_status.to_numpy(),
                                               roc_auc_score, repeats=3, seed=seed)
    instances = evaluation.head(global_rows)
    shap_global = global_shap(predict, instances[CREDIT_INPUTS], background)
    scores = predict(instances[CREDIT_INPUTS])
    examples = []
    for label, index in (("Mayor probabilidad de impago", int(np.argmax(scores))),
                         ("Menor probabilidad de impago", int(np.argmin(scores)))):
        explanation = explain_instance(predict, instances.loc[[index], CREDIT_INPUTS], background, scorer.threshold)
        examples.append({"case": label, "input": as_records(instances.loc[[index], CREDIT_INPUTS])[0],
                         "actual_default": int(instances.loan_status.iloc[index]), **explanation})
    occlusion = scorer.explain(as_records(instances.loc[[int(np.argmax(scores))], CREDIT_INPUTS])[0])
    return {"model_id": scorer.model_id, "threshold": scorer.threshold, "inputs": CREDIT_INPUTS,
            "permutation_importance": {**permutation, "metric": "ROC-AUC",
                                       "sample": {"rows": int(len(evaluation)), "positives": int(evaluation.loan_status.sum())},
                                       "note": "Muestra de Silver que puede incluir filas de entrenamiento del modelo; describe dependencia, no desempeño."},
            "global_shap": shap_global, "examples": examples,
            "occlusion_example": occlusion}, as_records(background)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--fraud-model", type=Path, default=ROOT / "artifacts/models/fraud-silver/model.joblib")
    parser.add_argument("--credit-model", type=Path, default=ROOT / "artifacts/models/credit/model.joblib")
    parser.add_argument("--d1", type=Path, default=ROOT / "data/gold/analytics/transactions.parquet")
    parser.add_argument("--credit-silver", type=Path, default=ROOT / "data/silver/credit/credit.parquet")
    parser.add_argument("--background-rows", type=int, default=60)
    parser.add_argument("--global-rows", type=int, default=160)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    started = time.perf_counter()
    payload, backgrounds = {}, {}
    for name, function, model, data in (("fraud", fraud_section, args.fraud_model, args.d1),
                                        ("credit", credit_section, args.credit_model, args.credit_silver)):
        try:
            payload[name], backgrounds[name] = function(model, data, args.seed, args.background_rows, args.global_rows)
        except (OSError, ValueError, KeyError) as exc:
            payload[name] = {"error": f"No disponible: {exc}"}
    if not backgrounds:
        parser.exit(1, "No se pudo explicar ningún modelo; preparar artefactos primero.\n")
    payload.update(backgrounds=backgrounds, duration_seconds=time.perf_counter() - started,
                   methods={"shap": "Shapley exacto intervencional sobre las variables de entrada (fondo de train).",
                            "lime": "LIME tabular binario (600 perturbaciones, núcleo exponencial).",
                            "permutation": "Caída media de la métrica al permutar cada variable (3 repeticiones).",
                            "occlusion": "Crédito: sustitución por mediana/moda de train (método histórico del módulo)."},
                   limitations=["Las explicaciones describen el modelo, no causas del fraude o del impago.",
                                "SHAP intervencional ignora dependencias entre variables al muestrear el fondo.",
                                "PaySim es simulado; el crédito proviene de una copia pública sin semántica confirmada."])
    path = write_insight("explainability", payload, sources=[ROOT / "src/bankshield/explain.py", Path(__file__)])
    print(f"Explicabilidad: {path}")
    for name in ("fraud", "credit"):
        section = payload[name]
        if "global_shap" in section:
            top = section["global_shap"]["mean_abs"][0]
            print(f"  {name}: variable más influyente {top['feature']} (|SHAP| medio {top['mean_abs_shap']:.4f})")
        else:
            print(f"  {name}: {section['error']}")


if __name__ == "__main__":
    main()

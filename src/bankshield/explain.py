"""Explicabilidad agnóstica al modelo: valores SHAP, LIME e importancia por permutación.

- **SHAP** (Lundberg y Lee, 2017): valores de Shapley intervencionales. Para p
  variables de entrada se enumeran las 2^p coaliciones (exacto) cuando p <= 10;
  el valor de una coalición S es la predicción media al fijar las variables de S
  en la instancia y tomar las demás de un fondo de referencia. Cumple
  eficiencia: base + suma(SHAP) = predicción. Es el mismo estimador que
  ``shap.KernelExplainer``/``ExactExplainer`` con fondo, sin depender del paquete.
- **LIME** (Ribeiro et al., 2016): representación binaria (conservar el valor de
  la instancia o sustituirlo por uno del fondo), núcleo exponencial y regresión
  ridge ponderada. Los coeficientes son el efecto local de cada variable.
- **Permutation importance**: caída de la métrica al permutar una variable.

Se explican las variables de entrada que recibe la API (antes de derivar
variables), para que el usuario entienda cada factor en sus propios términos.
"""

from itertools import combinations
from math import comb

import numpy as np
import pandas as pd
from sklearn.linear_model import Ridge

MAX_EXACT_FEATURES = 10


def _coalition_frame(instance, background, coalition, columns):
    frame = background.copy()
    for column in coalition:
        frame[column] = instance[column]
    return frame[columns]


def shap_values(predict, instance, background):
    """Valores de Shapley exactos de ``predict`` (DataFrame -> array) para una fila."""
    columns = list(background.columns)
    p = len(columns)
    if p > MAX_EXACT_FEATURES:
        raise ValueError("Demasiadas variables para el cálculo exacto")
    instance = instance[columns].iloc[0] if isinstance(instance, pd.DataFrame) else pd.Series(instance)[columns]
    subsets = [s for size in range(p + 1) for s in combinations(range(p), size)]
    batch = pd.concat([_coalition_frame(instance, background, [columns[i] for i in s], columns) for s in subsets],
                      ignore_index=True)
    predictions = np.asarray(predict(batch), dtype=float).reshape(len(subsets), len(background)).mean(axis=1)
    value = dict(zip(subsets, predictions))
    phi = np.zeros(p)
    for j in range(p):
        for subset in subsets:
            if j in subset:
                continue
            with_j = tuple(sorted((*subset, j)))
            weight = 1.0 / (p * comb(p - 1, len(subset)))
            phi[j] += weight * (value[with_j] - value[subset])
    base = value[()]
    prediction = value[tuple(range(p))]
    return {"base_value": float(base), "prediction": float(prediction),
            "values": {column: float(phi[i]) for i, column in enumerate(columns)},
            "additivity_gap": float(base + phi.sum() - prediction)}


def lime_explanation(predict, instance, background, samples=1000, kernel_width=0.75, seed=42):
    columns = list(background.columns)
    p = len(columns)
    rng = np.random.default_rng(seed)
    instance = instance[columns].iloc[0] if isinstance(instance, pd.DataFrame) else pd.Series(instance)[columns]
    z = rng.integers(0, 2, size=(samples, p))
    z[0] = 1
    donors = background.iloc[rng.integers(0, len(background), size=samples)].reset_index(drop=True)
    perturbed = donors.copy()
    for i, column in enumerate(columns):
        keep = z[:, i] == 1
        perturbed.loc[keep, column] = instance[column]
    perturbed = perturbed.astype(background.dtypes.to_dict())
    y = np.asarray(predict(perturbed[columns]), dtype=float)
    distance = np.sqrt((1 - z).sum(axis=1) / p)
    weights = np.exp(-(distance ** 2) / kernel_width ** 2)
    model = Ridge(alpha=1.0).fit(z, y, sample_weight=weights)
    fitted = model.predict(z)
    residual = np.average((y - fitted) ** 2, weights=weights)
    total = np.average((y - np.average(y, weights=weights)) ** 2, weights=weights)
    return {"intercept": float(model.intercept_), "prediction": float(y[0]),
            "weights": {column: float(model.coef_[i]) for i, column in enumerate(columns)},
            "local_r2": float(1 - residual / total) if total > 0 else None, "samples": samples,
            "representation": "1 = valor de la instancia, 0 = valor tomado del fondo"}


def ranked(values, instance=None, top=None):
    items = sorted(values.items(), key=lambda kv: -abs(kv[1]))
    rows = [{"feature": name, "effect": float(effect), "direction": "sube" if effect > 0 else "baja",
             **({"value": _plain(instance[name])} if instance is not None else {})} for name, effect in items]
    return rows[:top] if top else rows


def _plain(value):
    if isinstance(value, (np.generic,)):
        value = value.item()
    if isinstance(value, float) and not np.isfinite(value):
        return None
    return value


def explain_instance(predict, instance, background, threshold=None, lime_samples=600, seed=42):
    frame = instance if isinstance(instance, pd.DataFrame) else pd.DataFrame([instance])
    shap = shap_values(predict, frame, background)
    lime = lime_explanation(predict, frame, background, samples=lime_samples, seed=seed)
    row = frame.iloc[0]
    result = {"prediction": shap["prediction"], "base_value": shap["base_value"],
              "shap": ranked(shap["values"], row), "lime": ranked(lime["weights"], row),
              "lime_local_r2": lime["local_r2"], "additivity_gap": shap["additivity_gap"],
              "method": {"shap": "Shapley exacto intervencional (2^p coaliciones) sobre fondo de referencia",
                         "lime": "LIME tabular binario con núcleo exponencial y ridge ponderado"},
              "causal": False}
    if threshold is not None:
        result["threshold"] = float(threshold)
        result["label"] = "Alto riesgo" if shap["prediction"] >= threshold else "Bajo riesgo"
    return result


def global_shap(predict, instances, background):
    """Media del valor absoluto de SHAP por variable sobre varias instancias."""
    matrix = []
    for index in range(len(instances)):
        values = shap_values(predict, instances.iloc[[index]], background)["values"]
        matrix.append([values[c] for c in background.columns])
    matrix = np.asarray(matrix)
    order = np.argsort(np.abs(matrix).mean(axis=0))[::-1]
    columns = list(background.columns)
    return {"mean_abs": [{"feature": columns[i], "mean_abs_shap": float(np.abs(matrix[:, i]).mean()),
                          "mean_shap": float(matrix[:, i].mean())} for i in order],
            "instances": int(len(instances))}


def permutation_importance_frame(predict, frame, target, metric, repeats=5, seed=42):
    rng = np.random.default_rng(seed)
    baseline = metric(target, predict(frame))
    rows = []
    for column in frame.columns:
        drops = []
        for _ in range(repeats):
            shuffled = frame.copy()
            shuffled[column] = rng.permutation(shuffled[column].to_numpy())
            drops.append(baseline - metric(target, predict(shuffled)))
        rows.append({"feature": column, "importance": float(np.mean(drops)), "std": float(np.std(drops))})
    return {"baseline": float(baseline), "importances": sorted(rows, key=lambda r: -r["importance"])}

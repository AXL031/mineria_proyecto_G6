"""Valor de cuentas (RFM, LRFM, CLV, ABC/XYZ) y comparación de clustering.

Universo: cuentas destino de PaySim con al menos ``min_transactions``
recepciones, igual que el módulo de segmentos. La "compra" de e-commerce se
adapta a "operación recibida": recencia, frecuencia y monto se miden sobre las
recepciones de cada cuenta. El step de PaySim equivale a una hora simulada.

El agrupamiento usa solo variables LRFM (sin la etiqueta de fraude) y compara
K-Means, jerárquico (Ward), DBSCAN y K-Medoids sobre la misma muestra y el mismo
espacio estandarizado.
"""

import time

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.compute as pc
import pyarrow.parquet as pq
from sklearn.cluster import DBSCAN, AgglomerativeClustering, KMeans
from sklearn.decomposition import PCA
from sklearn.metrics import (adjusted_rand_score, calinski_harabasz_score, davies_bouldin_score,
                             pairwise_distances, silhouette_score)
from sklearn.neighbors import NearestNeighbors
from sklearn.preprocessing import StandardScaler

HOURS_PER_DAY = 24
LRFM_COLUMNS = ("length_days", "recency_days", "frequency", "monetary")
SEGMENT_ORDER = ("Alto valor", "Frecuentes", "Ocasionales", "En riesgo")


# ---------------------------------------------------------------------------
# Agregación por cuenta
# ---------------------------------------------------------------------------

def account_table(path, min_transactions=10, batch_rows=1_000_000):
    """Agrega recepciones por cuenta destino y por día, leyendo por lotes."""
    parquet = pq.ParquetFile(path)
    last_step = 0
    daily_parts = []
    for batch in parquet.iter_batches(batch_size=batch_rows, columns=["nameDest", "step", "amount", "isFraud"]):
        table = pa.Table.from_batches([batch])
        last_step = max(last_step, pc.max(table["step"]).as_py())
        day = pc.divide(pc.subtract(table["step"], 1), HOURS_PER_DAY)
        table = table.append_column("day", pc.cast(day, pa.int32()))
        daily_parts.append(table.group_by(["nameDest", "day"]).aggregate([
            ("amount", "sum"), ("amount", "count"), ("step", "min"), ("step", "max"), ("isFraud", "sum")]))
    daily = pa.concat_tables(daily_parts).group_by(["nameDest", "day"]).aggregate([
        ("amount_sum", "sum"), ("amount_count", "sum"), ("step_min", "min"), ("step_max", "max"),
        ("isFraud_sum", "sum")]).to_pandas()
    daily.columns = ["account", "day", "amount", "count", "first_step", "last_step", "fraud"]
    accounts = daily.groupby("account").agg(frequency=("count", "sum"), monetary=("amount", "sum"),
                                            first_step=("first_step", "min"), last_step=("last_step", "max"),
                                            active_days=("day", "nunique"), fraud=("fraud", "sum"))
    accounts = accounts[accounts.frequency >= min_transactions].copy()
    n_days = int(np.ceil(last_step / HOURS_PER_DAY))
    daily = daily[daily.account.isin(accounts.index)]
    pivot = daily.pivot_table(index="account", columns="day", values="amount", aggfunc="sum", fill_value=0.0)
    pivot = pivot.reindex(columns=range(n_days), fill_value=0.0)
    weekly = pivot.T.groupby(np.arange(n_days) // 7).sum().T
    accounts["daily_mean"] = pivot.mean(axis=1)
    accounts["weekly_cv"] = weekly.std(axis=1, ddof=0) / weekly.mean(axis=1).replace(0, np.nan)
    accounts["recency_days"] = (last_step - accounts.last_step) / HOURS_PER_DAY
    accounts["length_days"] = (accounts.last_step - accounts.first_step) / HOURS_PER_DAY
    accounts["fraud_rate"] = accounts.fraud / accounts.frequency
    return accounts.reset_index(), {"last_step": int(last_step), "observed_days": n_days}


# ---------------------------------------------------------------------------
# RFM, LRFM, CLV y ABC/XYZ
# ---------------------------------------------------------------------------

def _quintile(series, ascending=True):
    ranks = series.rank(method="first", ascending=ascending)
    return pd.qcut(ranks, 5, labels=[1, 2, 3, 4, 5]).astype(int)


def rfm_scores(accounts):
    frame = accounts.copy()
    frame["R"] = _quintile(frame.recency_days, ascending=False)   # menor recencia -> 5
    frame["F"] = _quintile(frame.frequency)
    frame["M"] = _quintile(frame.monetary)
    frame["L"] = _quintile(frame.length_days)
    frame["RFM"] = frame.R.astype(str) + frame.F.astype(str) + frame.M.astype(str)
    frame["rfm_segment"] = np.select(
        [(frame.R >= 4) & (frame.F >= 4) & (frame.M >= 4),
         (frame.R <= 2) & ((frame.F >= 3) | (frame.M >= 3)),
         frame.F >= 4],
        ["Alto valor", "En riesgo", "Frecuentes"], default="Ocasionales")
    return frame


def clv(frame, horizon_days=30):
    """CLV heurístico: valor diario observado x horizonte x probabilidad de seguir activa.

    La probabilidad de actividad decae con la recencia relativa al intervalo
    medio entre recepciones (modelo exponencial simple). Es una estimación
    descriptiva sobre datos simulados, no un valor monetario real.
    """
    span = frame.length_days.clip(lower=1.0)
    interval = span / (frame.frequency - 1).clip(lower=1)
    p_active = np.exp(-frame.recency_days / interval.clip(lower=1e-6)).clip(0, 1)
    daily_value = frame.monetary / span
    out = frame.copy()
    out["p_active"] = p_active
    out["clv_horizon"] = daily_value * horizon_days * p_active
    return out


def abc_xyz(frame):
    out = frame.sort_values("monetary", ascending=False).copy()
    share = out.monetary.cumsum() / out.monetary.sum()
    out["ABC"] = np.where(share <= 0.80, "A", np.where(share <= 0.95, "B", "C"))
    cv = out.weekly_cv.fillna(np.inf)
    out["XYZ"] = np.where(cv <= 0.5, "X", np.where(cv <= 1.0, "Y", "Z"))
    return out


# ---------------------------------------------------------------------------
# Clustering
# ---------------------------------------------------------------------------

def lrfm_matrix(frame):
    values = np.log1p(frame[list(LRFM_COLUMNS)].to_numpy(dtype=float))
    return StandardScaler().fit_transform(values)


def k_medoids(matrix, k, seed=42, max_iter=30, update_sample=1500):
    """K-Medoids por alternancia (asignar / mejor medoide por grupo).

    La actualización de cada medoide evalúa a lo sumo ``update_sample``
    candidatos del grupo (variante tipo CLARA) para acotar memoria.
    """
    rng = np.random.default_rng(seed)
    medoids = rng.choice(len(matrix), size=k, replace=False)
    labels = None
    for _ in range(max_iter):
        distances = pairwise_distances(matrix, matrix[medoids])
        new_labels = distances.argmin(axis=1)
        if labels is not None and np.array_equal(new_labels, labels):
            break
        labels = new_labels
        for cluster in range(k):
            members = np.flatnonzero(labels == cluster)
            if not len(members):
                continue
            candidates = members if len(members) <= update_sample else rng.choice(members, update_sample, replace=False)
            cost = pairwise_distances(matrix[candidates], matrix[members]).sum(axis=1)
            medoids[cluster] = candidates[cost.argmin()]
    return labels, medoids


def dbscan_eps(matrix, min_samples, quantile=0.90):
    distances, _ = NearestNeighbors(n_neighbors=min_samples).fit(matrix).kneighbors(matrix)
    return float(np.quantile(distances[:, -1], quantile))


def tune_dbscan(matrix, min_samples, seed, quantiles=(0.5, 0.6, 0.7, 0.8, 0.9), max_noise=0.30):
    """Elige eps entre percentiles de la distancia k-vecino sin usar etiquetas.

    Criterio fijado de antemano: 2 a 10 grupos, ruido <= ``max_noise`` y mayor
    silueta (sin ruido). Si ninguno cumple, se conserva el percentil 90.
    """
    distances, _ = NearestNeighbors(n_neighbors=min_samples).fit(matrix).kneighbors(matrix)
    grid, best = [], None
    for quantile in quantiles:
        eps = float(np.quantile(distances[:, -1], quantile))
        labels = DBSCAN(eps=eps, min_samples=min_samples).fit_predict(matrix)
        score = _scores(matrix, labels, seed)
        entry = {"quantile": quantile, "eps": eps, "clusters": score["clusters"],
                 "noise_share": score["noise_share"], "silhouette": score.get("silhouette")}
        grid.append(entry)
        if 2 <= entry["clusters"] <= 10 and entry["noise_share"] <= max_noise and entry["silhouette"] is not None:
            if best is None or entry["silhouette"] > best["silhouette"]:
                best = entry
    chosen = best or grid[-1]
    return chosen["eps"], grid, chosen["quantile"]


def _scores(matrix, labels, seed):
    mask = labels >= 0
    clusters = len(set(labels[mask]))
    result = {"clusters": clusters, "noise_share": float(1 - mask.mean()),
              "sizes": {str(int(label)): int(count) for label, count in zip(*np.unique(labels, return_counts=True))}}
    if clusters >= 2 and mask.sum() > clusters:
        sample = min(int(mask.sum()), 5000)
        result["silhouette"] = float(silhouette_score(matrix[mask], labels[mask], sample_size=sample, random_state=seed))
        result["davies_bouldin"] = float(davies_bouldin_score(matrix[mask], labels[mask]))
        result["calinski_harabasz"] = float(calinski_harabasz_score(matrix[mask], labels[mask]))
    else:
        result.update(silhouette=None, davies_bouldin=None, calinski_harabasz=None,
                      undefined_reason="Menos de dos grupos sin ruido.")
    return result


def name_clusters(frame, labels):
    """Nombra grupos según sus medianas de LRFM (ordenación por valor y recencia)."""
    names = {}
    profile = frame.assign(cluster=labels)[labels >= 0].groupby("cluster").agg(
        recency=("recency_days", "median"), frequency=("frequency", "median"), monetary=("monetary", "median"))
    remaining = list(profile.index)
    if not remaining:
        return names
    order = [("Alto valor", lambda p: p.monetary.rank() + p.frequency.rank()),
             ("En riesgo", lambda p: p.recency.rank()),
             ("Frecuentes", lambda p: p.frequency.rank())]
    for name, key in order:
        if not remaining:
            break
        chosen = key(profile.loc[remaining]).idxmax()
        names[int(chosen)] = name
        remaining.remove(chosen)
    for index, cluster in enumerate(remaining):
        names[int(cluster)] = "Ocasionales" if index == 0 else f"Ocasionales {index + 1}"
    return names


def compare_clustering(frame, sample_size=8000, k_range=range(2, 7), min_samples=15, seed=42):
    rng = np.random.default_rng(seed)
    sample = frame.iloc[np.sort(rng.choice(len(frame), size=min(sample_size, len(frame)), replace=False))].reset_index(drop=True)
    matrix = lrfm_matrix(sample)
    selection = {}
    for k in k_range:
        labels = KMeans(n_clusters=k, n_init=10, random_state=seed).fit_predict(matrix)
        selection[str(k)] = float(silhouette_score(matrix, labels, sample_size=min(5000, len(matrix)), random_state=seed))
    chosen_k = int(max(selection, key=selection.get))
    business_k = 4
    methods, labels_by = {}, {}

    def run(name, fn):
        started = time.perf_counter()
        labels = np.asarray(fn())
        methods[name] = {"seconds": time.perf_counter() - started, **_scores(matrix, labels, seed)}
        labels_by[name] = labels

    run("kmeans", lambda: KMeans(n_clusters=business_k, n_init=10, random_state=seed).fit_predict(matrix))
    run("hierarchical_ward", lambda: AgglomerativeClustering(n_clusters=business_k, linkage="ward").fit_predict(matrix))
    run("k_medoids", lambda: k_medoids(matrix, business_k, seed)[0])
    eps, grid, quantile = tune_dbscan(matrix, min_samples, seed)
    run("dbscan", lambda: DBSCAN(eps=eps, min_samples=min_samples).fit_predict(matrix))
    methods["dbscan"]["params"] = {"eps": eps, "min_samples": min_samples, "eps_quantile": quantile, "grid": grid,
                                   "eps_rule": "percentil de la distancia k-vecino; 2-10 grupos, ruido <= 30%, mayor silueta"}
    names = list(labels_by)
    agreement = {f"{a}~{b}": float(adjusted_rand_score(labels_by[a], labels_by[b]))
                 for i, a in enumerate(names) for b in names[i + 1:]}
    named = {}
    for name, labels in labels_by.items():
        mapping = name_clusters(sample, labels)
        profile = sample.assign(cluster=labels).groupby("cluster").agg(
            accounts=("account", "count"), recency_days=("recency_days", "median"),
            frequency=("frequency", "median"), monetary=("monetary", "median"),
            length_days=("length_days", "median"), clv=("clv_horizon", "median"),
            fraud_rate=("fraud_rate", "mean")).reset_index()
        profile["segment"] = profile.cluster.map(lambda c: "Ruido" if c < 0 else mapping.get(int(c), str(c)))
        named[name] = profile.to_dict(orient="records")
    projection = PCA(n_components=2, random_state=seed).fit(matrix)
    coords = projection.transform(matrix)
    points = rng.choice(len(matrix), size=min(1500, len(matrix)), replace=False)
    scatter = [{"pc1": float(coords[i, 0]), "pc2": float(coords[i, 1]),
                **{name: int(labels_by[name][i]) for name in names}} for i in points]
    valid = {name: value["silhouette"] for name, value in methods.items() if value.get("silhouette") is not None}
    return {"sample_size": len(sample), "feature_space": ["log1p(" + c + ") estandarizado" for c in LRFM_COLUMNS],
            "k_selection": {"kmeans_silhouette_by_k": selection, "best_k_by_silhouette": chosen_k,
                            "business_k": business_k,
                            "note": "Se compara con k=4 para mapear los cuatro segmentos de negocio; el mejor k por silueta se informa aparte."},
            "methods": methods, "agreement_ari": agreement, "profiles": named,
            "pca_explained_variance": [float(v) for v in projection.explained_variance_ratio_],
            "scatter": scatter, "best_by_silhouette": max(valid, key=valid.get) if valid else None}

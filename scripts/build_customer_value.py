"""Construye RFM/LRFM/CLV/ABC-XYZ por cuenta y compara cuatro algoritmos de clustering.

Uso:
    python scripts/build_customer_value.py --input data/gold/transactions/transactions_mart.parquet
"""

import argparse
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.insights import write_insight
from bankshield.models.customer_value import (SEGMENT_ORDER, abc_xyz, account_table, clv, compare_clustering,
                                              rfm_scores)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, default=ROOT / "data/gold/transactions/transactions_mart.parquet")
    parser.add_argument("--min-transactions", type=int, default=10)
    parser.add_argument("--sample-size", type=int, default=8000)
    parser.add_argument("--horizon-days", type=int, default=30)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    started = time.perf_counter()
    try:
        accounts, meta = account_table(args.input, args.min_transactions)
        frame = abc_xyz(clv(rfm_scores(accounts), args.horizon_days))
        clustering = compare_clustering(frame, args.sample_size, seed=args.seed)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"No se pudo construir el valor de cuentas: {exc}\n")
    segments = (frame.groupby("rfm_segment").agg(accounts=("account", "count"), recency_days=("recency_days", "median"),
                                                  frequency=("frequency", "median"), monetary=("monetary", "median"),
                                                  clv=("clv_horizon", "median"), fraud_rate=("fraud_rate", "mean"))
                .reindex(SEGMENT_ORDER).dropna(how="all").reset_index())
    abc = frame.groupby("ABC").agg(accounts=("account", "count"), monetary=("monetary", "sum")).reset_index()
    abc["monetary_share"] = abc.monetary / abc.monetary.sum()
    matrix = frame.pivot_table(index="ABC", columns="XYZ", values="account", aggfunc="count", fill_value=0)
    top = frame.nlargest(25, "clv_horizon")[["account", "recency_days", "frequency", "monetary", "length_days",
                                              "R", "F", "M", "L", "RFM", "rfm_segment", "clv_horizon", "p_active",
                                              "ABC", "XYZ"]]
    payload = {
        "source": str(args.input.relative_to(ROOT)) if args.input.is_relative_to(ROOT) else args.input.name,
        "universe": f"Cuentas destino con al menos {args.min_transactions} recepciones",
        "accounts": int(len(frame)), **meta, "horizon_days": args.horizon_days,
        "definitions": {
            "recency_days": "Días entre la última recepción y el último step observado.",
            "frequency": "Número de recepciones.", "monetary": "Monto total recibido (unidades simuladas).",
            "length_days": "Días entre la primera y la última recepción (L de LRFM).",
            "R/F/M/L": "Quintiles 1-5; R=5 es la recencia más reciente.",
            "clv_horizon": "Valor diario observado x horizonte x probabilidad exponencial de seguir activa.",
            "ABC": "A: cuentas que acumulan el 80% del monto; B: siguiente 15%; C: resto.",
            "XYZ": "Coeficiente de variación del monto semanal recibido: X <= 0.5, Y <= 1.0, Z > 1.0."},
        "rfm_segments": segments.to_dict(orient="records"),
        "abc": abc.to_dict(orient="records"),
        "abc_xyz_matrix": {str(row): {str(col): int(value) for col, value in values.items()}
                           for row, values in matrix.to_dict(orient="index").items()},
        "rfm_distribution": {key: frame[key].describe().to_dict() for key in
                             ("recency_days", "frequency", "monetary", "length_days", "clv_horizon")},
        "top_clv_accounts": top.to_dict(orient="records"),
        "clustering": clustering,
        "duration_seconds": time.perf_counter() - started,
        "limitations": [
            "PaySim es simulado: las cuentas no son clientes reales y el monto no tiene moneda.",
            "Recencia y duración se miden en horas simuladas (31 días); el CLV es heurístico.",
            "El clustering no usa la etiqueta de fraude; fraud_rate solo describe los grupos.",
            "DBSCAN, jerárquico y K-Medoids se comparan en una muestra para acotar memoria."],
    }
    path = write_insight("customer_value", payload, sources=[ROOT / "src/bankshield/models/customer_value.py", Path(__file__)])
    best = clustering["best_by_silhouette"]
    print(f"Cuentas: {len(frame)}; mejor silueta: {best}; reporte: {path}")
    for name, value in clustering["methods"].items():
        print(f"  {name:18s} grupos={value['clusters']} silueta={value.get('silhouette')} ruido={value['noise_share']:.3f}")


if __name__ == "__main__":
    main()

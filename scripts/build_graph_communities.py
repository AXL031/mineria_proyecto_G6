"""Detecta comunidades en la red transaccional y en la red de categorías de reclamos.

Uso:
    python scripts/build_graph_communities.py --rows 600000
"""

import argparse
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.insights import write_insight
from bankshield.models.graph_communities import (complaint_communities, load_complaints, transaction_communities,
                                                 transaction_window)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--transactions", type=Path, default=ROOT / "data/gold/transactions/transactions_mart.parquet")
    parser.add_argument("--complaints", type=Path, default=ROOT / "data/silver/complaints/complaints.parquet")
    parser.add_argument("--rows", type=int, default=600_000, help="Prefijo temporal de operaciones para la red PaySim.")
    parser.add_argument("--min-count", type=int, default=50)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    started = time.perf_counter()
    try:
        transactions = transaction_communities(transaction_window(args.transactions, args.rows), args.seed)
        complaints = complaint_communities(load_complaints(args.complaints), args.seed, args.min_count)
    except (OSError, ValueError, KeyError) as exc:
        parser.exit(1, f"No se pudieron calcular las comunidades: {exc}\n")
    payload = {"transactions_network": transactions, "complaints_network": complaints,
               "duration_seconds": time.perf_counter() - started,
               "limitations": [
                   "La red PaySim usa un prefijo temporal de operaciones; las fuentes no se enlazan entre sí.",
                   "Las comunidades de reclamos reflejan co-ocurrencias registradas por CFPB, no causalidad.",
                   "Louvain y la propagación de etiquetas son estocásticos; se fija la semilla."]}
    path = write_insight("graph_communities", payload, sources=[ROOT / "src/bankshield/models/graph_communities.py", Path(__file__)])
    print(f"PaySim: {transactions['louvain']['communities']} comunidades (Q={transactions['louvain']['modularity']:.3f}); "
          f"reclamos: {complaints['louvain']['communities']} (Q={complaints['louvain']['modularity']:.3f}); {path}")


if __name__ == "__main__":
    main()

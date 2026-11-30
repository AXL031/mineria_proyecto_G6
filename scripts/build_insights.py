"""Genera todos los reportes de cierre (``artifacts/reports/insights``) en orden.

Requiere los datos preparados por ``scripts/prepare_demo.py`` (D1, Silver de
crédito y reclamos, mart transaccional) y los modelos de fraude y crédito.
Cada paso es independiente: si uno falla, se informa y se continúa.

Uso:
    python scripts/build_insights.py
    python scripts/build_insights.py --only explainability --only drift
"""

import argparse
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
STEPS = {
    "associations_comparison": ["scripts/compare_association_algorithms.py"],
    "customer_value": ["scripts/build_customer_value.py"],
    "graph_communities": ["scripts/build_graph_communities.py"],
    "text_topics": ["scripts/build_text_topics.py"],
    "models": ["scripts/build_model_insights.py"],
    "explainability": ["scripts/build_explainability.py"],
    "drift": ["scripts/monitor_drift.py"],
}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", action="append", choices=list(STEPS))
    args = parser.parse_args()
    failures = []
    for name, command in STEPS.items():
        if args.only and name not in args.only:
            continue
        started = time.perf_counter()
        print(f"== {name}", flush=True)
        result = subprocess.run([sys.executable, *command], cwd=ROOT)
        print(f"   {'ok' if result.returncode == 0 else 'FALLÓ'} en {time.perf_counter() - started:.1f} s", flush=True)
        if result.returncode:
            failures.append(name)
    if failures:
        parser.exit(1, f"Pasos fallidos: {', '.join(failures)}\n")


if __name__ == "__main__":
    main()

"""Empaqueta los artefactos mínimos para desplegar la demo (Docker / Railway).

Copia a ``deploy/bundle/`` solo lo que la API lee en tiempo de consulta:
modelos (sin predicciones masivas), reportes JSON, Gold pequeños, un Silver de
reclamos reducido a tres columnas y un prefijo del CSV de PaySim para la página
de redes. El resultado (~decenas de MB) se incluye en la imagen o se sube a un
volumen; no se versiona en Git.

Uso:
    python scripts/build_deploy_bundle.py [--graph-rows 100000] [--archive]
"""

import argparse
from pathlib import Path
import shutil
import sys
import tarfile

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
COPY = [
    "artifacts/models/fraud-silver/model.joblib", "artifacts/models/fraud-silver/metrics.json",
    "artifacts/models/fraud-silver/patterns.json",
    "artifacts/models/credit/model.joblib", "artifacts/models/credit/metrics.json",
    "artifacts/models/complaints/model.joblib", "artifacts/models/complaints/metrics.json",
    "artifacts/models/regression/model.joblib", "artifacts/models/regression/metrics.json",
    "artifacts/models/regression/examples.json",
    "artifacts/models/associations/rules.json",
    "artifacts/reports/segments.json", "artifacts/reports/forecast_monitoring.json",
    "artifacts/reports/forecast_comparison.json", "artifacts/reports/graph/comparison.json",
    "artifacts/reports/complaints/error_examples.json",
    "data/gold/forecast/transactions_hourly.parquet", "data/gold/segments/account_segments.parquet",
]
PAYSIM = "data/bronze/transactions/PS_20174392719_1491204439457_log.csv"
COMPLAINTS = "data/silver/complaints/complaints.parquet"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "deploy/bundle")
    parser.add_argument("--graph-rows", type=int, default=100_000)
    parser.add_argument("--archive", action="store_true", help="Crear además deploy/bundle.tar.gz")
    args = parser.parse_args()
    if args.output.exists():
        shutil.rmtree(args.output)
    args.output.mkdir(parents=True, exist_ok=True)
    (args.output / ".gitkeep").touch()  # el Dockerfile copia la carpeta aunque el paquete esté vacío
    missing, total = [], 0
    for relative in COPY:
        source = ROOT / relative
        if not source.is_file():
            missing.append(relative)
            continue
        target = args.output / relative
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        total += target.stat().st_size
    complaints = ROOT / COMPLAINTS
    if complaints.is_file():
        target = args.output / COMPLAINTS
        target.parent.mkdir(parents=True, exist_ok=True)
        pd.read_parquet(complaints, columns=["date_received", "product", "has_narrative"]).to_parquet(target, index=False)
        total += target.stat().st_size
    else:
        missing.append(COMPLAINTS)
    paysim = ROOT / PAYSIM
    if paysim.is_file() and paysim.stat().st_size > 1000:
        target = args.output / PAYSIM
        target.parent.mkdir(parents=True, exist_ok=True)
        pd.read_csv(paysim, nrows=args.graph_rows).to_csv(target, index=False)
        total += target.stat().st_size
    else:
        missing.append(PAYSIM + " (requiere git lfs pull)")
    print(f"Paquete en {args.output}: {total / 1e6:.1f} MB")
    if missing:
        print("Faltan (esas páginas responderán 503 en la demo):", *missing, sep="\n  - ")
    if args.archive:
        archive = args.output.with_suffix(".tar.gz")
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(args.output, arcname=".")
        print(f"Archivo: {archive} ({archive.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

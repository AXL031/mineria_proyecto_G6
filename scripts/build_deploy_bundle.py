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
from tempfile import TemporaryDirectory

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


def build_bundle(root, output, graph_rows):
    root = root.resolve()
    output = output.resolve()
    sources = [root / relative for relative in (*COPY, COMPLAINTS, PAYSIM)]
    if root.is_relative_to(output) or any(source.is_relative_to(output) for source in sources):
        raise ValueError("El destino debe ser independiente de los datos y artefactos originales.")
    missing = [str(source.relative_to(root)) for source in sources if not source.is_file() or not source.stat().st_size]
    paysim = root / PAYSIM
    if paysim.is_file() and 0 < paysim.stat().st_size <= 1000:
        missing.append(PAYSIM + " (requiere git lfs pull)")
    if missing:
        raise ValueError("Faltan artefactos. Ejecuta prepare_demo.py --scope full.\n  - " + "\n  - ".join(missing))
    if graph_rows < 1:
        raise ValueError("--graph-rows debe ser positivo.")
    if output.exists() and not output.is_dir():
        raise ValueError("El destino debe ser una carpeta.")

    output.parent.mkdir(parents=True, exist_ok=True)
    with TemporaryDirectory(dir=output.parent, prefix=".bundle-") as temporary:
        workspace = Path(temporary)
        staged = workspace / "new"
        staged.mkdir()
        (staged / ".gitkeep").touch()
        for relative in COPY:
            target = staged / relative
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(root / relative, target)
        complaints = staged / COMPLAINTS
        complaints.parent.mkdir(parents=True, exist_ok=True)
        columns = ["date_received", "product", "has_narrative"]
        pd.read_parquet(root / COMPLAINTS, columns=columns).to_parquet(complaints, index=False)
        graph = staged / PAYSIM
        graph.parent.mkdir(parents=True, exist_ok=True)
        pd.read_csv(paysim, nrows=graph_rows).to_csv(graph, index=False)
        total = sum(path.stat().st_size for path in staged.rglob("*") if path.is_file())

        previous = workspace / "previous"
        if output.exists():
            output.rename(previous)
        try:
            staged.rename(output)
        except OSError:
            if previous.exists():
                previous.rename(output)
            raise
    return total


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, default=ROOT / "deploy/bundle")
    parser.add_argument("--graph-rows", type=int, default=100_000)
    parser.add_argument("--archive", action="store_true", help="Crear además deploy/bundle.tar.gz")
    args = parser.parse_args()
    try:
        total = build_bundle(ROOT, args.output, args.graph_rows)
    except (ValueError, OSError) as exc:
        parser.exit(1, f"No se pudo preparar el paquete: {exc}\n")
    print(f"Paquete en {args.output}: {total / 1e6:.1f} MB")
    if args.archive:
        archive = args.output.with_suffix(".tar.gz")
        with tarfile.open(archive, "w:gz") as tar:
            tar.add(args.output, arcname=".")
        print(f"Archivo: {archive} ({archive.stat().st_size / 1e6:.1f} MB)")
    return 0


if __name__ == "__main__":
    sys.exit(main())

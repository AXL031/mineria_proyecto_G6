"""Compara líneas base, Holt-Winters y modelos de la familia ARIMA."""

from __future__ import annotations

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.evaluation.forecast import (
    generate_expanding_windows,
    run_forecast_model_evaluation,
)


def resolve(root: Path, value: str | Path) -> Path:
    path = Path(value)
    return path if path.is_absolute() else root / path


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--config",
        type=Path,
        default=ROOT / "configs" / "forecast.json",
        help="Configuración. Valor predeterminado: configs/forecast.json",
    )
    parser.add_argument("--input", type=Path, help="Parquet Gold temporal")
    parser.add_argument("--output", type=Path, help="Reporte JSON de métricas")
    experiments = parser.add_mutually_exclusive_group()
    experiments.add_argument(
        "--include-arima", action="store_true", help="Añade ARIMA a la comparación"
    )
    experiments.add_argument(
        "--extended", action="store_true", help="Compara también ARIMAX, SARIMA y SARIMAX"
    )
    parser.add_argument(
        "--alternate-origins", action="store_true", help="Usa ventanas anteriores con otro origen horario"
    )
    args = parser.parse_args()
    if args.alternate_origins and not args.extended:
        parser.error("--alternate-origins requiere --extended")

    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        evaluation_config = dict(config["evaluation"])
        evaluation_config.update(config["model_evaluation"])
        if args.include_arima or args.extended:
            preset = config["arima_evaluation"]
            evaluation_config.update(
                preset, models={**evaluation_config["models"], **preset["models"]}
            )
        if args.extended:
            preset = config["extended_model_evaluation"]
            evaluation_config.update(
                preset, models={**evaluation_config["models"], **preset["models"]}
            )
        if args.alternate_origins:
            alternate = config["alternate_origin_evaluation"]
            windows = generate_expanding_windows(
                **alternate["windows"], horizon=evaluation_config["horizon"]
            )
            evaluation_config.update(
                experiment_id=alternate["experiment_id"],
                report_json=alternate["report_json"],
                backtest_windows=[asdict(window) for window in windows],
            )
        input_path = resolve(ROOT, args.input or config["output"])
        output_path = resolve(
            ROOT,
            args.output or evaluation_config["report_json"],
        )
        report = run_forecast_model_evaluation(
            input_path,
            output_path,
            evaluation_config,
            base_dir=ROOT,
        )
    except (
        ImportError,
        KeyError,
        OSError,
        TypeError,
        ValueError,
        json.JSONDecodeError,
    ) as exc:
        parser.exit(1, f"Error: {exc}\n")

    print(f"Experimento: {report['experiment_id']}")
    print(
        f"Ventanas: {len(report['windows'])} | "
        f"Horizonte: {report['protocol']['horizon']} steps"
    )
    for target, models in report["aggregates"].items():
        summary = " | ".join(
            f"{model}: MAE={metrics['mae']:.4f}"
            for model, metrics in models.items()
        )
        print(f"{target}: {summary}")
    print(f"Reporte JSON: {output_path}")


if __name__ == "__main__":
    main()

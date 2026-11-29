"""Prepara el pronóstico SARIMA que sirve la demo, sin ajustar modelos por HTTP."""

import argparse
import json
import sys
from dataclasses import asdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from bankshield.evaluation.forecast import backtest_windows_from_config, split_backtest_window
from bankshield.preparation import atomic_json
from bankshield.services.forecast import load_forecast_series, prepare_sarima_comparison


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, default=ROOT / "configs/forecast.json")
    parser.add_argument("--input", type=Path, help="Parquet Gold temporal")
    parser.add_argument("--output", type=Path, help="Reporte JSON de pronóstico")
    args = parser.parse_args()

    try:
        config = json.loads(args.config.read_text(encoding="utf-8"))
        demo = config["demo_comparison"]
        model = config["extended_model_evaluation"]["models"][demo["model"]]
        cutoff = config["evaluation"]["operational_period"]["end_step"]
        series = load_forecast_series(ROOT / (args.input or config["output"]))
        report = prepare_sarima_comparison(
            series, cutoff_step=cutoff, horizon=demo["horizon"], **model,
        )
        windows = {window.id: window for window in backtest_windows_from_config(config["evaluation"])}
        window = windows[demo["backtest_window"]]
        train, _ = split_backtest_window(series, window)
        train.attrs.update(series.attrs)
        historical = prepare_sarima_comparison(
            train, cutoff_step=window.train_end_step, horizon=window.horizon, **model,
        )
        report["backtest"] = {"window": asdict(window), "predictions": historical["predictions"]}
        output = ROOT / (args.output or demo["report_json"])
        atomic_json(output, report)
    except (ImportError, KeyError, OSError, TypeError, ValueError) as exc:
        parser.exit(1, f"Error al preparar SARIMA: {exc}\n")

    print(f"Comparación SARIMA preparada hasta un horizonte de {demo['horizon']} pasos: {output}")


if __name__ == "__main__":
    main()

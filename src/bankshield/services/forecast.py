"""Servicio de proyección temporal para la API y el panel."""

from __future__ import annotations

from collections.abc import Mapping
from hashlib import sha256
from io import BytesIO
from pathlib import Path

import numpy as np
import pandas as pd

from bankshield.evaluation.forecast import BacktestWindow, mean_absolute_error, split_backtest_window
from bankshield.models.forecast import arima_forecast, naive_forecast


TARGETS = ("transaction_count", "total_amount")
COMPARISON_SCHEMA_VERSION = 1


def load_forecast_series(path: Path) -> pd.DataFrame:
    data = path.read_bytes()
    series = pd.read_parquet(BytesIO(data))
    series.attrs["source_sha256"] = sha256(data).hexdigest()
    return series


def _validated_series(series: pd.DataFrame, target: str) -> pd.DataFrame:
    if target not in TARGETS:
        raise ValueError("Objetivo de pronóstico no soportado")
    if not isinstance(series, pd.DataFrame):
        raise TypeError("La serie debe ser un DataFrame")
    missing = sorted({"step", target}.difference(series.columns))
    if missing:
        raise ValueError("Faltan columnas de la serie: " + ", ".join(missing))
    if series.empty:
        raise ValueError("La serie temporal está vacía")

    selected = series.loc[:, ["step", target]].copy().sort_values("step")
    selected["step"] = pd.to_numeric(selected["step"], errors="coerce")
    selected[target] = pd.to_numeric(selected[target], errors="coerce")
    if selected.isna().any().any() or not np.isfinite(selected).all().all():
        raise ValueError("La serie contiene valores inválidos")
    if not np.equal(selected["step"], np.floor(selected["step"])).all():
        raise ValueError("Los steps deben ser enteros")
    selected["step"] = selected["step"].astype("int64")
    if selected["step"].duplicated().any():
        raise ValueError("La serie contiene steps duplicados")
    expected = np.arange(selected["step"].min(), selected["step"].max() + 1)
    if not np.array_equal(selected["step"].to_numpy(), expected):
        raise ValueError("La serie debe contener steps consecutivos")
    if (selected[target] < 0).any():
        raise ValueError("El objetivo debe ser no negativo")
    return selected.reset_index(drop=True)


def _positive_integer(name: str, value: object, maximum: int) -> int:
    if isinstance(value, bool) or not isinstance(value, int) or not 1 <= value <= maximum:
        raise ValueError(f"{name} debe estar entre 1 y {maximum}")
    return value


def _history_rows(selected: pd.DataFrame, target: str, history_steps: int) -> list[dict]:
    return [
        {"step": int(row.step), "value": float(getattr(row, target))}
        for row in selected.tail(history_steps).itertuples(index=False)
    ]


def _through_cutoff(series: pd.DataFrame, target: str, cutoff_step: int) -> pd.DataFrame:
    selected = _validated_series(series, target)
    selected = selected.loc[selected["step"] <= cutoff_step]
    if selected.empty or selected["step"].iloc[-1] != cutoff_step:
        raise ValueError("La serie no contiene el paso de corte operativo")
    return selected


def _empirical_change_interval(
    values: np.ndarray,
    forecast: np.ndarray,
    *,
    lower_quantile: float = 0.1,
    upper_quantile: float = 0.9,
) -> tuple[np.ndarray, np.ndarray]:
    lower = np.empty(len(forecast), dtype="float64")
    upper = np.empty(len(forecast), dtype="float64")
    for index, prediction in enumerate(forecast, start=1):
        changes = values[index:] - values[:-index]
        lower[index - 1] = max(
            0.0,
            min(prediction, prediction + np.quantile(changes, lower_quantile)),
        )
        upper[index - 1] = max(
            prediction,
            prediction + np.quantile(changes, upper_quantile),
        )
    return lower, upper


def build_forecast_projection(
    series: pd.DataFrame,
    *,
    target: str,
    horizon: int = 24,
    history_steps: int = 168,
) -> dict[str, object]:
    """Construye una proyección Naive y un intervalo empírico no calibrado."""

    horizon = _positive_integer("horizon", horizon, 168)
    history_steps = _positive_integer("history_steps", history_steps, 718)
    selected = _validated_series(series, target)
    if len(selected) <= horizon:
        raise ValueError("La serie no tiene historial suficiente para el horizonte")

    values = selected[target].to_numpy(dtype="float64")
    prediction = naive_forecast(values, horizon)
    lower, upper = _empirical_change_interval(values, prediction)
    last_step = int(selected["step"].iloc[-1])
    forecast = [
        {
            "step": last_step + offset,
            "prediction": float(prediction[offset - 1]),
            "lower": float(lower[offset - 1]),
            "upper": float(upper[offset - 1]),
        }
        for offset in range(1, horizon + 1)
    ]
    return {
        "target": target,
        "selected_model": "naive",
        "last_observed_step": last_step,
        "last_observed_value": float(values[-1]),
        "horizon": horizon,
        "history": _history_rows(selected, target, history_steps),
        "forecast": forecast,
        "uncertainty": {
            "method": "empirical_horizon_change_quantiles",
            "lower_quantile": 0.1,
            "upper_quantile": 0.9,
            "calibrated": False,
        },
        "simulation_data": True,
        "limitations": [
            "Naive repite la última observación y no anticipa cambios de régimen.",
            "El intervalo resume cambios históricos y no tiene cobertura calibrada.",
            "Los steps son horas simuladas de PaySim, no fechas reales.",
        ],
    }


def prepare_sarima_comparison(
    series: pd.DataFrame,
    *,
    cutoff_step: int,
    horizon: int,
    order: list[int],
    seasonal_order: list[int],
) -> dict[str, object]:
    """Ajusta SARIMA offline con ambos objetivos y conserva las proyecciones."""
    predictions = {}
    for target in TARGETS:
        selected = _through_cutoff(series, target, cutoff_step)
        predictions[target] = arima_forecast(
            selected[target].to_numpy(), horizon, order=order, seasonal_order=seasonal_order,
        ).tolist()
    return {
        "schema_version": COMPARISON_SCHEMA_VERSION,
        "source_sha256": series.attrs["source_sha256"],
        "cutoff_step": cutoff_step,
        "order": order,
        "seasonal_order": seasonal_order,
        "predictions": predictions,
    }


def build_forecast_comparison(
    series: pd.DataFrame,
    comparison: Mapping[str, object],
    *,
    target: str,
    horizon: int,
    history_steps: int,
) -> dict[str, object]:
    """Sirve Naive y el SARIMA preparado sobre el mismo corte operativo."""
    horizon = _positive_integer("horizon", horizon, 168)
    history_steps = _positive_integer("history_steps", history_steps, 718)
    _validate_comparison_source(series, comparison)
    cutoff_step = comparison["cutoff_step"]
    selected = _through_cutoff(series, target, cutoff_step)
    naive, sarima = _comparison_predictions(selected[target], comparison["predictions"][target], horizon)

    return {
        "target": target,
        "cutoff_step": int(cutoff_step),
        "last_observed_value": float(selected[target].iloc[-1]),
        "horizon": horizon,
        "sarima_order": _sarima_label(comparison),
        "history": _history_rows(selected, target, history_steps),
        "forecast": [
            {"step": int(cutoff_step) + offset, "naive": float(baseline), "sarima": float(candidate)}
            for offset, (baseline, candidate) in enumerate(zip(naive, sarima), start=1)
        ],
        "simulation_data": True,
    }


def _validate_comparison_source(series: pd.DataFrame, comparison: Mapping[str, object]) -> None:
    if (comparison["schema_version"] != COMPARISON_SCHEMA_VERSION
            or comparison["source_sha256"] != series.attrs["source_sha256"]):
        raise ValueError("La comparación SARIMA pertenece a otra versión de la serie Gold")


def _comparison_predictions(history, prepared_sarima, horizon: int) -> tuple[np.ndarray, np.ndarray]:
    sarima = np.asarray(prepared_sarima[:horizon], dtype="float64")
    if sarima.shape != (horizon,) or not np.isfinite(sarima).all() or (sarima < 0).any():
        raise ValueError("La comparación SARIMA no cubre el horizonte solicitado")
    return naive_forecast(history, horizon), sarima


def _sarima_label(comparison: Mapping[str, object]) -> str:
    order = tuple(comparison["order"])
    seasonal_order = tuple(comparison["seasonal_order"])
    return f"SARIMA{order}{seasonal_order}".replace(" ", "")


def build_forecast_backtest(
    series: pd.DataFrame, comparison: Mapping[str, object], *, target: str,
) -> dict[str, object]:
    """Compara pronósticos preparados con los valores observados tras el corte."""
    _validate_comparison_source(series, comparison)
    backtest = comparison["backtest"]
    window = BacktestWindow(**backtest["window"])
    train, test = split_backtest_window(_validated_series(series, target), window)
    naive, sarima = _comparison_predictions(train[target], backtest["predictions"][target], window.horizon)
    observed = test[target].to_numpy()
    return {
        "target": target,
        "cutoff_step": window.train_end_step,
        "start_step": window.test_start_step,
        "end_step": window.test_end_step,
        "horizon": window.horizon,
        "sarima_order": _sarima_label(comparison),
        "mae": {"naive": mean_absolute_error(observed, naive), "sarima": mean_absolute_error(observed, sarima)},
        "points": [
            {"step": int(step), "observed": float(actual), "naive": float(baseline), "sarima": float(candidate)}
            for step, actual, baseline, candidate in zip(test["step"], observed, naive, sarima)
        ],
        "simulation_data": True,
    }


def monitoring_summary(report: Mapping[str, object]) -> dict[str, object]:
    """Valida los campos mínimos del reporte antes de exponerlo por HTTP."""

    required = (
        "experiment_id",
        "reference",
        "observed",
        "changes",
        "type_mix",
        "thresholds",
        "alerts",
        "alert_count",
        "status",
        "limitations",
    )
    missing = sorted(set(required).difference(report))
    if missing:
        raise ValueError("El reporte de monitoreo está incompleto: " + ", ".join(missing))
    if report["status"] not in {"stable", "change_detected"}:
        raise ValueError("El estado de monitoreo no es compatible")
    return {key: report[key] for key in required}

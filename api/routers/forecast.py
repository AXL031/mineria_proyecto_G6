"""Endpoints de proyección y monitoreo temporal."""

from __future__ import annotations

import json
import logging
import os
from functools import lru_cache
from pathlib import Path
from typing import Literal

import pandas as pd
from fastapi import APIRouter, Depends, HTTPException, Query

from bankshield.services.forecast import (
    build_forecast_backtest,
    build_forecast_comparison,
    build_forecast_projection,
    load_forecast_series,
    monitoring_summary,
)


router = APIRouter(prefix="/forecast", tags=["Pronósticos"])
logger = logging.getLogger(__name__)
ROOT = Path(__file__).resolve().parents[2]
DEFAULT_GOLD = ROOT / "data/gold/forecast/transactions_hourly.parquet"
DEFAULT_MONITORING = ROOT / "artifacts/reports/forecast_monitoring.json"
DEFAULT_COMPARISON = ROOT / "artifacts/reports/forecast_comparison.json"


@lru_cache(maxsize=1)
def _load_series(path: str, modified: int, size: int) -> pd.DataFrame:
    return load_forecast_series(Path(path))


def get_series() -> pd.DataFrame:
    path = Path(os.environ.get("BANKSHIELD_FORECAST_GOLD", str(DEFAULT_GOLD)))
    try:
        stat = path.stat()
        return _load_series(str(path.resolve()), stat.st_mtime_ns, stat.st_size)
    except Exception as exc:
        logger.exception("No se pudo cargar la serie Gold temporal")
        raise HTTPException(
            503,
            "Serie Gold temporal no disponible; ejecutar build_forecast_gold.py.",
        ) from exc


@lru_cache(maxsize=1)
def _load_report(path: str, modified: int, size: int) -> dict[str, object]:
    return json.loads(Path(path).read_text(encoding="utf-8"))


def get_monitoring_report() -> dict[str, object]:
    path = Path(
        os.environ.get("BANKSHIELD_FORECAST_MONITORING", str(DEFAULT_MONITORING))
    )
    try:
        stat = path.stat()
        return _load_report(str(path.resolve()), stat.st_mtime_ns, stat.st_size)
    except Exception as exc:
        logger.exception("No se pudo cargar el reporte de monitoreo temporal")
        raise HTTPException(
            503,
            "Monitoreo temporal no disponible; ejecutar monitor_forecast_shift.py.",
        ) from exc


def get_comparison_report() -> dict[str, object]:
    path = Path(os.environ.get("BANKSHIELD_FORECAST_COMPARISON", str(DEFAULT_COMPARISON)))
    try:
        stat = path.stat()
        return _load_report(str(path.resolve()), stat.st_mtime_ns, stat.st_size)
    except (OSError, ValueError) as exc:
        logger.exception("No se pudo cargar la comparación SARIMA")
        raise HTTPException(503, "Comparación SARIMA no disponible; ejecutar prepare_forecast_comparison.py.") from exc


@router.get("/projection")
def projection(
    target: Literal["transaction_count", "total_amount"] = "transaction_count",
    horizon: int = Query(default=24, ge=1, le=168),
    history_steps: int = Query(default=168, ge=24, le=718),
    series: pd.DataFrame = Depends(get_series),
):
    try:
        return build_forecast_projection(
            series,
            target=target,
            horizon=horizon,
            history_steps=history_steps,
        )
    except (TypeError, ValueError) as exc:
        raise HTTPException(500, "La serie Gold no cumple el contrato temporal.") from exc


@router.get("/monitoring")
def monitoring(report: dict[str, object] = Depends(get_monitoring_report)):
    try:
        return monitoring_summary(report)
    except ValueError as exc:
        raise HTTPException(503, "El reporte de monitoreo no es compatible.") from exc


@router.get("/comparison")
def forecast_comparison(
    target: Literal["transaction_count", "total_amount"] = "transaction_count",
    horizon: int = Query(default=24, ge=1, le=168),
    history_steps: int = Query(default=168, ge=24, le=718),
    include_backtest: bool = False,
    series: pd.DataFrame = Depends(get_series),
    report: dict[str, object] = Depends(get_comparison_report),
):
    try:
        result = build_forecast_comparison(
            series, report, target=target, horizon=horizon, history_steps=history_steps,
        )
        if include_backtest:
            backtest = build_forecast_backtest(series, report, target=target)
            if backtest["end_step"] != result["cutoff_step"]:
                raise ValueError("La evaluación histórica debe terminar en el corte de la proyección")
            result["backtest"] = backtest
        return result
    except (KeyError, TypeError, ValueError) as exc:
        logger.warning("Comparación SARIMA incompatible: %s", exc)
        raise HTTPException(503, "Comparación SARIMA incompatible; ejecutar prepare_forecast_comparison.py.") from exc

"""Deterministic fixture and bounded response contract for the default demo."""

from datetime import datetime, timedelta
from math import sin
from typing import Literal, TypedDict

from aq.domain import HORIZONS, HOUR, STATIONS, History, Observation, utc_hour
from aq.registry import BASELINES, Registry, evaluate_point

ISSUE = utc_hour("2017-02-26T12:00:00+08:00")
Mode = Literal["fresh", "stale", "missing"]


class Point(TypedDict):
    at: str
    pm25: float | None


class Prediction(TypedDict):
    horizon: int
    target_at: str
    model: str
    value: float
    lower: float | None
    upper: float | None
    persistence: float | None
    seasonal: float | None


class Snapshot(TypedDict):
    mode: str
    dataset: str
    station: str
    scenario: Mode
    issue_at: str
    latest_at: str | None
    input_age_hours: int | None
    status: str
    reason: str
    interval_basis: str
    model_version: str
    unit: str
    observations: list[Point]
    forecasts: list[Prediction]


def fixture(station: str, scenario: Mode) -> History:
    offset = STATIONS.index(station)
    rows: dict[datetime, Observation] = {}
    for age in range(48, -1, -1):
        at = ISSUE - HOUR * age
        missing = scenario == "missing" and age < 13 or scenario == "stale" and age < 4
        concentration = 57 + offset * 2 + 21 * sin((48 - age) / 5.6) + 7 * sin(age * 0.73)
        rows[at] = Observation(station, at, None if missing else round(concentration, 1))
    return History(rows)


def snapshot(
    station: str, scenario: Mode, history: History | None = None,
    registry: Registry | None = None, degraded: str | None = None,
) -> Snapshot:
    demo = history is None
    history = history if history is not None else fixture(station, scenario)
    latest = history.latest(ISSUE)
    age = (ISSUE - latest) // HOUR if latest is not None else None
    forecasts: list[Prediction] = []
    status = "withheld"
    reason = "insufficient_recent_data"
    if age is not None and age <= 6:
        status, reason = ("fallback", "input_stale") if age > 2 else ("baseline", "baseline_active")
        if status != "fallback" and registry:
            if all(model.name in BASELINES for model in registry.horizons.values()):
                status, reason = "baseline", "calibrated_baseline"
            else:
                status, reason = "registered", "registered_version"
        if status != "fallback" and degraded:
            status, reason = "fallback", degraded
        width: float | None
        for horizon in HORIZONS:
            persistence = history.baseline(ISSUE, horizon, "persistence")
            seasonal = history.baseline(ISSUE, horizon, "seasonal")
            if demo:
                method = "persistence" if status == "fallback" or seasonal is None else "seasonal"
                value = persistence if method == "persistence" else seasonal
                width = {1: 8, 6: 24, 24: 45}[horizon]
            else:
                model = registry.horizons[horizon] if registry else None
                method, value, width = evaluate_point(model, history, ISSUE, horizon, status == "fallback")
            assert value is not None
            forecasts.append({
                "horizon": horizon, "target_at": (ISSUE + timedelta(hours=horizon)).isoformat(),
                "model": method, "value": value, "lower": max(0, value - width) if width is not None else None,
                "upper": value + width if width is not None else None, "persistence": persistence,
                "seasonal": seasonal,
            })
    return {
        "mode": "historical_replay", "dataset": "synthetic_fixture" if demo else "uci_beijing_501",
        "station": station, "scenario": scenario, "issue_at": ISSUE.isoformat(),
        "latest_at": latest.isoformat() if latest else None, "input_age_hours": age,
        "status": status, "reason": reason,
        "interval_basis": ("illustrative" if demo else
                           "calibration_90" if any(p["lower"] is not None for p in forecasts) else "unavailable"),
        "model_version": registry.fingerprint if registry and status in ("registered", "baseline") else "baseline",
        "unit": "µg/m³", "observations": [
            {"at": (ISSUE - hours * HOUR).isoformat(), "pm25": history.pm(ISSUE - hours * HOUR)}
            for hours in range(24, -1, -1)
        ],
        "forecasts": forecasts,
    }

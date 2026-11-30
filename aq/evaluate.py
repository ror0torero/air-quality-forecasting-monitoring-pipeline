"""Expanding-window evaluation with separated calibration and locked test periods."""

import hashlib
import importlib.metadata
import json
import math
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from statistics import mean
from typing import Any

from aq.domain import FEATURES, HORIZONS, HOUR, History, utc_hour
from aq.source import FIRST, Dataset

SEED = 501
HELD = "Dingling"
CUTS = tuple(utc_hour(text + "T00:00:00+08:00") for text in (
    "2014-09-01", "2015-01-01", "2015-05-01", "2015-09-01",
    "2016-03-01", "2016-09-01", "2017-03-01",
))
BASELINES = ("persistence", "seasonal")
METHODS = BASELINES + ("ridge", "hist_gradient_boosting")
MIN_TEST_COVERAGE = 0.85


@dataclass(frozen=True)
class Example:
    station: str
    issue: datetime
    target_at: datetime
    target: float
    persistence: float
    seasonal: float
    features: tuple[float | None, ...]
    input_gap: bool


def within(example: Example, start: datetime, stop: datetime) -> bool:
    return start <= example.issue and example.target_at < stop


def examples(
    dataset: Dataset, horizon: int,
    feature_cache: dict[tuple[str, datetime], tuple[float | None, ...]],
) -> list[Example]:
    result: list[Example] = []
    for station, rows in dataset.rows.items():
        history = History(rows)
        for issue in rows:
            target_at = issue + horizon * HOUR
            target = history.pm(target_at)
            if target is None:
                continue
            latest = history.latest(issue)
            if latest is None or issue - latest > 2 * HOUR:
                continue
            persistence = history.pm(latest)
            seasonal = history.baseline(issue, horizon, "seasonal")
            if persistence is None or seasonal is None:
                continue
            key = (station, issue)
            values = feature_cache.get(key)
            if values is None:
                values = history.features(issue)
                feature_cache[key] = values
            result.append(Example(station, issue, target_at, target, persistence, seasonal,
                                  values, history.pm(issue) is None or values[9] != 6))
    return result


def fit(method: str, rows: list[Example]) -> Any:
    from sklearn.ensemble import HistGradientBoostingRegressor
    from sklearn.impute import SimpleImputer
    from sklearn.linear_model import Ridge
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler

    if not rows:
        raise ValueError("empty training partition")
    if method == "ridge":
        model = make_pipeline(SimpleImputer(strategy="median", add_indicator=True),
                              StandardScaler(), Ridge(alpha=10.0))
    else:
        model = HistGradientBoostingRegressor(
            max_iter=120, max_leaf_nodes=31, learning_rate=0.08,
            l2_regularization=1.0, early_stopping=False, random_state=SEED,
        )
    matrix = [[float("nan") if v is None else v for v in r.features] for r in rows]
    return model.fit(matrix, [row.target for row in rows])


def predict(method: str, rows: list[Example], model: Any = None) -> list[float]:
    if method == "persistence":
        return [row.persistence for row in rows]
    if method == "seasonal":
        return [row.seasonal for row in rows]
    matrix = [[float("nan") if v is None else v for v in r.features] for r in rows]
    return [max(0.0, float(value)) for value in model.predict(matrix)] if rows else []


def radius(rows: list[Example], estimates: list[float], coverage: float = 0.90) -> float:
    errors = sorted(abs(p - r.target) for r, p in zip(rows, estimates, strict=True))
    order = math.ceil((len(errors) + 1) * coverage)
    if not 1 <= order <= len(errors):
        raise ValueError("calibration sample too small for requested coverage")
    return errors[order - 1]


def summary(rows: list[tuple[Example, float]], width: float | None = None) -> dict[str, int | float | None]:
    if not rows:
        return {"n": 0, "mae": None, "rmse": None, "bias": None, "coverage": None, "width": None}
    errors = [forecast - r.target for r, forecast in rows]
    result: dict[str, int | float | None] = {
        "n": len(rows), "mae": mean(map(abs, errors)), "rmse": math.sqrt(mean(x * x for x in errors)),
        "bias": mean(errors), "coverage": None, "width": None,
    }
    if width is not None:
        result["coverage"] = mean(max(0, p - width) <= r.target <= p + width for r, p in rows)
        result["width"] = mean(p + width - max(0, p - width) for _, p in rows)
    return result


def breakdown(rows: list[Example], predictions: list[float], width: float) -> dict[str, Any]:
    paired = list(zip(rows, predictions, strict=True))
    return {
        "overall": summary(paired, width),
        "station": {station: summary([p for p in paired if p[0].station == station], width)
                    for station in sorted({r.station for r in rows})},
        "target_ge_150": summary([p for p in paired if p[0].target >= 150], width),
        "recent_input_gap": summary([p for p in paired if p[0].input_gap], width),
    }


def assess(dataset: Dataset, destination: Path, baselines_only: bool = False) -> None:
    methods = BASELINES if baselines_only else METHODS
    destination.mkdir(parents=True, exist_ok=False)
    report: dict[str, Any] = {
        "dataset_sha256": dataset.sha256, "seed": SEED, "features": FEATURES,
        "dependencies": {p: importlib.metadata.version(p) for p in ("numpy", "scikit-learn", "skops")}
        if not baselines_only else {},
        "cuts_utc": [t.isoformat() for t in CUTS],
        "training_configuration": {"ridge_alpha": 10.0, "boosting_iterations": 120,
                                   "boosting_leaves": 31, "boosting_learning_rate": 0.08,
                                   "boosting_l2": 1.0, "promotion_mae_gain": 0.02,
                                   "release_min_test_coverage": MIN_TEST_COVERAGE},
        "held_out_station": HELD, "held_station_uses_own_issue_time_history": True,
        "station_rows": {station: len(rows) for station, rows in dataset.rows.items()},
        "horizons": {},
    }
    registry = {}
    feature_cache: dict[tuple[str, datetime], tuple[float | None, ...]] = {}
    for horizon in HORIZONS:
        rows = examples(dataset, horizon, feature_cache)
        fitting_pool = [r for r in rows if r.station != HELD]
        rolling = []
        totals = dict.fromkeys(methods, 0.0)
        for begin, end in zip(CUTS[:3], CUTS[1:4], strict=True):
            train = [r for r in fitting_pool if within(r, FIRST, begin)]
            validation = [r for r in fitting_pool if within(r, begin, end)]
            scores = {}
            for method in methods:
                model = fit(method, train) if method not in BASELINES else None
                estimate = predict(method, validation, model)
                score = summary(list(zip(validation, estimate, strict=True)))
                totals[method] += sum(abs(x - r.target) for r, x in zip(validation, estimate, strict=True))
                scores[method] = score
            rolling.append({"start": begin.isoformat(), "end": end.isoformat(),
                            "train_n": len(train), "models": scores})
        best_baseline = min(BASELINES, key=lambda method: totals[method])
        best = min(methods, key=lambda method: totals[method])
        if best not in BASELINES and totals[best] > 0.98 * totals[best_baseline]:
            best = best_baseline
        fit_rows = [r for r in fitting_pool if within(r, FIRST, CUTS[4])]
        calib = [r for r in fitting_pool if within(r, CUTS[4], CUTS[5])]
        locked = [r for r in fitting_pool if within(r, CUTS[5], CUTS[6])]
        held = [r for r in rows if r.station == HELD and within(r, CUTS[5], CUTS[6])]
        comparisons = {}
        manifest: dict[str, Any] = {"models": {}}
        candidate = None
        for method in methods:
            model = fit(method, fit_rows) if method not in BASELINES else None
            width = radius(calib, predict(method, calib, model))
            comparisons[method] = {
                "calibration_radius": width, "calibration_n": len(calib),
                "locked": breakdown(locked, predict(method, locked, model), width),
                "held_station": breakdown(held, predict(method, held, model), width),
            }
            manifest["models"][method] = {"radius": width}
            if method == best:
                candidate = model
        served = best
        failures = []
        if candidate is not None:
            baseline_test = comparisons[best_baseline]["locked"]["overall"]
            locked_test = comparisons[best]["locked"]["overall"]
            held_test = comparisons[best]["held_station"]["overall"]
            if locked_test["mae"] > baseline_test["mae"]:
                failures.append("locked_mae_exceeds_baseline")
            if locked_test["coverage"] < MIN_TEST_COVERAGE or held_test["coverage"] < MIN_TEST_COVERAGE:
                failures.append("interval_coverage_below_release_floor")
            if failures:
                served = best_baseline
            else:
                import skops.io

                artifact = destination / f"{best}-{horizon}.skops"
                skops.io.dump(candidate, artifact)
                manifest["models"][best].update({
                    "filename": artifact.name, "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
                })
        manifest["selected"] = served
        registry[str(horizon)] = manifest
        report["horizons"][str(horizon)] = {
            "eligible_n": len(rows), "final_train_n": len(fit_rows), "rolling": rolling,
            "chosen_on_validation": best, "registered_method": served,
            "release_gate_failures": failures, "models": comparisons,
        }
        print(f"{horizon}h: validation selected {best}; register {served}; "
              f"{len(locked)} locked examples; {len(held)} held-out examples", flush=True)
    (destination / "evaluation.json").write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8", newline="\n")
    (destination / "registry.json").write_text(json.dumps(
        {"dataset_sha256": dataset.sha256, "features": FEATURES, "horizons": registry}, indent=2
    ) + "\n", encoding="utf-8", newline="\n")

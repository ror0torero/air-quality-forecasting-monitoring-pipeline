"""Load an explicitly selected manifest by digest, then validate model archives."""

import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from datetime import datetime

from aq.domain import FEATURES, HORIZONS, History

BASELINES = {"seasonal", "persistence"}
LEARNED = {"ridge", "hist_gradient_boosting"}
MAX_ARTIFACT = 32 * 1024 * 1024


@dataclass(frozen=True)
class HorizonModel:
    name: str
    estimator: Any
    widths: dict[str, float]


@dataclass(frozen=True)
class Registry:
    fingerprint: str
    horizons: dict[int, HorizonModel]


def checked_bytes(path: Path, expected: str) -> bytes:
    with path.open("rb") as stream:
        data = stream.read(MAX_ARTIFACT + 1)
    if len(data) > MAX_ARTIFACT or hashlib.sha256(data).hexdigest() != expected:
        raise ValueError(f"artifact integrity check failed for {path.name}")
    return data


def load_registry(manifest_path: Path, expected: str) -> Registry:
    from math import isfinite

    obj = json.loads(checked_bytes(manifest_path, expected))
    if tuple(obj["features"]) != FEATURES or set(obj["horizons"]) != set(map(str, HORIZONS)):
        raise ValueError("registry uses an incompatible feature or horizon contract")
    candidates = {}
    for h in HORIZONS:
        entry = obj["horizons"][str(h)]
        method = entry["selected"]
        if method not in BASELINES | LEARNED or not BASELINES <= entry["models"].keys():
            raise ValueError("invalid registry model")
        widths = {key: float(item["radius"]) for key, item in entry["models"].items()}
        if any(not isfinite(w) or w < 0 for w in widths.values()):
            raise ValueError("invalid interval width")
        model = None
        if method in LEARNED:
            import skops.io

            selected = entry["models"][method]
            filename = f"{method}-{h}.skops"
            if selected["filename"] != filename:
                raise ValueError("unexpected model filename")
            binary = checked_bytes(manifest_path.parent / filename, selected["sha256"])
            approved = {
                "sklearn._loss._loss.CyHalfSquaredError",
                "sklearn._loss.loss.HalfSquaredError",
                "sklearn._loss.link.IdentityLink",
                "sklearn._loss.link.Interval",
                "sklearn.ensemble._hist_gradient_boosting.binning._BinMapper",
                "sklearn.ensemble._hist_gradient_boosting.predictor.TreePredictor",
                "numpy.dtype",
            }
            types = set(skops.io.get_untrusted_types(data=binary))
            if not types <= approved:
                raise ValueError(f"unsupported estimator types: {sorted(types - approved)}")
            model = skops.io.loads(binary, trusted=sorted(types))
            if getattr(model, "n_features_in_", None) != len(FEATURES):
                raise ValueError("invalid estimator feature count")
        candidates[h] = HorizonModel(method, model, widths)
    return Registry(expected, candidates)


def evaluate_point(model: HorizonModel | None, history: History, issue: datetime, horizon: int, stale: bool) -> tuple[str, float, float | None]:
    desired = model.name if model and not stale else "persistence"
    point: float | None
    if desired in LEARNED and model:
        values = [[float("nan") if v is None else v for v in history.features(issue)]]
        point = max(0.0, float(model.estimator.predict(values)[0]))
    else:
        point = history.baseline(issue, horizon, desired)
    if point is None:
        desired = "persistence"
        point = history.baseline(issue, horizon, desired)
    if point is None:
        raise ValueError("no eligible baseline")
    width = model.widths.get(desired) if model and not stale else None
    return desired, point, width

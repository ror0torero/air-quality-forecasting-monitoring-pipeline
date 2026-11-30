import hashlib
import importlib.util
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase, skipUnless

from aq.domain import FEATURES, HOUR
from aq.evaluate import Example, fit, predict
from aq.registry import evaluate_point, load_registry
from aq.replay import ISSUE, fixture

HAS_ML = all(importlib.util.find_spec(package) for package in ("sklearn", "skops"))


@skipUnless(HAS_ML, "requires the optional ML dependencies")
class LearnedArtifactTests(TestCase):
    def test_serialized_candidates_match_issue_time_prediction(self) -> None:
        import skops.io

        station = "Tiantan"
        history = fixture(station, "fresh")
        rows = [
            Example(
                station, issue, issue + HOUR, target=float(offset + 15),
                persistence=20.0, seasonal=25.0,
                features=history.features(issue), input_gap=False,
            )
            for offset in range(90)
            for issue in (ISSUE - (offset % 22) * HOUR,)
        ]
        for method in ("ridge", "hist_gradient_boosting"):
            with self.subTest(method=method), TemporaryDirectory() as path:
                folder = Path(path)
                estimator = fit(method, rows)
                artifact = folder / f"{method}-1.skops"
                skops.io.dump(estimator, artifact)
                baseline = {"selected": "persistence", "models": {
                    "persistence": {"radius": 7.0}, "seasonal": {"radius": 8.0},
                }}
                learned = {
                    "radius": 10.0, "filename": artifact.name,
                    "sha256": hashlib.sha256(artifact.read_bytes()).hexdigest(),
                }
                entries = {"1": {"selected": method, "models": {**baseline["models"], method: learned}},
                           "6": baseline, "24": baseline}
                manifest = folder / "registry.json"
                manifest.write_text(json.dumps({"features": FEATURES, "horizons": entries}))
                registry = load_registry(manifest, hashlib.sha256(manifest.read_bytes()).hexdigest())
                name, estimate, interval = evaluate_point(registry.horizons[1], history, ISSUE, 1, False)
                self.assertEqual(name, method)
                self.assertAlmostEqual(estimate, predict(method, rows[:1], estimator)[0])
                self.assertEqual(interval, 10.0)

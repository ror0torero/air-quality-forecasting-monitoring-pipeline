from datetime import timedelta
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
import hashlib
import json

from aq.domain import HOUR, Observation
from aq.evaluate import CUTS, assess
from aq.registry import load_registry
from aq.source import Dataset


class EvaluationSmokeTests(TestCase):
    def test_baseline_cli_core_emits_separate_report_and_manifest(self) -> None:
        histories = {}
        for station in ("Aotizhongxin", "Dingling"):
            rows = {}
            for first in [CUTS[0] - timedelta(days=4), *CUTS[:-1]]:
                for index in range(120):
                    at = first + index * HOUR
                    rows[at] = Observation(station, at, float(20 + index % 30))
            histories[station] = dict(sorted(rows.items()))
        with TemporaryDirectory() as directory:
            root = Path(directory) / "baseline"
            assess(Dataset("1" * 64, histories), root, baselines_only=True)
            manifest = root / "registry.json"
            registry = load_registry(manifest, hashlib.sha256(manifest.read_bytes()).hexdigest())
            self.assertEqual(set(registry.horizons), {1, 6, 24})
            results = json.loads((root / "evaluation.json").read_text(encoding="utf-8"))
            for item in results["horizons"].values():
                branch = item["models"]["persistence"]
                self.assertGreater(branch["calibration_n"], 0)
                self.assertGreater(branch["locked"]["overall"]["n"], 0)
                self.assertGreater(branch["held_station"]["overall"]["n"], 0)
                self.assertEqual(set(branch["held_station"]["station"]), {"Dingling"})

from unittest import TestCase

from aq.demo import dataset, real_snapshot
from aq.domain import STATIONS
from aq.replay import ISSUE


class RealReplayTests(TestCase):
    def test_seed_manifest_and_calibrated_forecasts(self) -> None:
        rows, registry = dataset()
        self.assertEqual(set(rows), set(STATIONS))
        self.assertEqual(sum(map(len, rows.values())), 876)
        fresh = real_snapshot("Tiantan", "fresh")
        self.assertEqual(fresh["dataset"], "uci_beijing_501")
        self.assertEqual(fresh["model_version"], registry.fingerprint)
        self.assertEqual(fresh["issue_at"], ISSUE.isoformat())
        self.assertEqual(fresh["interval_basis"], "calibration_90")
        self.assertEqual([p["horizon"] for p in fresh["forecasts"]], [1, 6, 24])
        for point in fresh["forecasts"]:
            self.assertIsNotNone(point["lower"])
            self.assertIsNotNone(point["upper"])

    def test_lag_scenarios_do_not_show_hidden_observations(self) -> None:
        stale = real_snapshot("Tiantan", "stale")
        missing = real_snapshot("Tiantan", "missing")
        self.assertEqual(stale["status"], "fallback")
        self.assertGreaterEqual(stale["input_age_hours"], 4)
        self.assertEqual(missing["status"], "withheld")
        self.assertEqual(missing["forecasts"], [])
        self.assertEqual(len(stale["observations"]), 25)
        self.assertIsNone(stale["observations"][-1]["pm25"])

from datetime import UTC, datetime
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase

from aq.domain import HOUR, STATIONS, History, Observation, utc_hour
from aq.evaluate import Example, radius, within
from aq.registry import checked_bytes
from aq.replay import ISSUE, fixture, snapshot


class ContractTests(TestCase):
    def test_future_rows_do_not_change_features(self) -> None:
        history = fixture(STATIONS[0], "fresh")
        enriched = dict(history.rows)
        enriched[ISSUE + HOUR] = Observation(STATIONS[0], ISSUE + HOUR, 500)
        self.assertEqual(history.features(ISSUE), History(enriched).features(ISSUE))
        self.assertEqual(history.baseline(ISSUE, 24, "seasonal"), history.pm(ISSUE))

    def test_hour_conversion_and_validation(self) -> None:
        self.assertEqual(ISSUE, datetime(2017, 2, 26, 4, tzinfo=UTC))
        with self.assertRaises(ValueError):
            utc_hour("2017-02-26T12:00:00")
        with self.assertRaises(ValueError):
            Observation(STATIONS[0], ISSUE, float("nan"))

    def test_targets_at_cutoff_are_excluded(self) -> None:
        row = Example(STATIONS[0], ISSUE, ISSUE + HOUR, 10, 20, 30, (), False)
        self.assertFalse(within(row, ISSUE, ISSUE + HOUR))
        self.assertTrue(within(row, ISSUE, ISSUE + 2 * HOUR))

    def test_offline_replay_states_and_bounds(self) -> None:
        fresh = snapshot(STATIONS[0], "fresh")
        stale = snapshot(STATIONS[0], "stale")
        missing = snapshot(STATIONS[0], "missing")
        self.assertEqual((fresh["status"], stale["status"], missing["status"]),
                         ("baseline", "fallback", "withheld"))
        self.assertEqual(stale["input_age_hours"], 4)
        self.assertEqual(len(fresh["observations"]), 25)
        self.assertEqual(len(stale["forecasts"]), 3)
        self.assertEqual(missing["forecasts"], [])
        self.assertTrue(all(p["model"] == "persistence" for p in stale["forecasts"]))

    def test_calibration_rank_and_artifact_digest(self) -> None:
        row = Example(STATIONS[0], ISSUE, ISSUE + HOUR, 10, 20, 30, (), False)
        self.assertEqual(radius([row] * 10, list(range(10))), 10)
        with TemporaryDirectory() as folder:
            path = Path(folder) / "model"
            path.write_bytes(b"tampered")
            with self.assertRaises(ValueError):
                checked_bytes(path, "0" * 64)

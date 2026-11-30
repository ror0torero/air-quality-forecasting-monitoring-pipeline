import os
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest import TestCase, skipUnless
from uuid import uuid4

from aq.domain import HOUR, STATIONS, Observation
from aq.replay import ISSUE, snapshot


@skipUnless(os.environ.get("AQ_TEST_POSTGRES") == "1", "requires disposable PostgreSQL")
class PostgresTests(TestCase):
    def setUp(self) -> None:
        from aq import db

        self.db = db
        with db.connect() as connection:
            current = connection.execute("SELECT current_database()").fetchone()
            if current is None or not current[0].startswith("aq_test"):
                self.fail("migration tests require a disposable aq_test database")
        db.migrate(0)
        db.migrate()
        self.station = STATIONS[0]

    def test_ingestion_upgrade_backfill_and_idempotence(self) -> None:
        db = self.db
        db.migrate(1)
        latest = Observation(self.station, ISSUE, 25.0)
        late = Observation(self.station, ISSUE - HOUR, 30.0)
        self.assertEqual(db.ingest(self.station, "test", [latest, late, latest, None]),
                         {"inserted": 2, "duplicates": 1, "late": 1, "corrupt": 1})
        db.migrate()
        self.assertEqual(db.history(self.station, ISSUE).pm(ISSUE - HOUR), 30)
        self.assertEqual(db.ingest(self.station, "repeat", [Observation(self.station, ISSUE, 50)]),
                         {"inserted": 0, "duplicates": 1, "late": 0, "corrupt": 0})
        self.assertEqual(db.history(self.station, ISSUE).pm(ISSUE), 25)

    def test_lease_expiration_fences_old_worker(self) -> None:
        db = self.db
        request = uuid4()
        job = db.enqueue(self.station, "fresh", request)
        self.assertEqual(db.enqueue(self.station, "fresh", request), job)
        first = db.claim()
        assert first is not None
        self.assertIsNone(db.claim())
        with db.connect() as conn:
            conn.execute("UPDATE jobs SET lease_until=now() - interval '1 second' WHERE id=%s", (job,))
        second = db.claim()
        assert second is not None
        self.assertEqual(second.attempt, 2)
        view = snapshot(self.station, "fresh")
        self.assertFalse(db.publish(first, view))
        self.assertIsNone(db.latest(self.station, "fresh"))
        self.assertTrue(db.publish(second, view))
        self.assertFalse(db.publish(second, view))
        self.assertEqual(db.latest(self.station, "fresh"), view)

    def test_concurrent_claim_and_dead_letter_replay(self) -> None:
        db = self.db
        job = db.enqueue(self.station, "stale", uuid4())
        with ThreadPoolExecutor(max_workers=4) as runners:
            claims = list(runners.map(lambda _: db.claim(), range(4)))
        found = [claim for claim in claims if claim is not None]
        self.assertEqual(len(found), 1)
        claim = found[0]
        for attempt in range(1, 5):
            self.assertEqual(claim.attempt, attempt)
            db.fail(claim, "simulated")
            if attempt < 4:
                with db.connect() as conn:
                    conn.execute("UPDATE jobs SET available_at=now() WHERE id=%s", (job,))
                claimed = db.claim()
                assert claimed is not None
                claim = claimed
        self.assertIsNone(db.claim())
        rerun = db.replay_job(job)
        self.assertNotEqual(rerun, job)
        from aq.worker import work_once

        self.assertTrue(work_once("synthetic_fixture", Path(".")))
        view = db.latest(self.station, "stale")
        assert view is not None
        self.assertEqual(view["status"], "fallback")
        with db.connect() as conn:
            logged = conn.execute("SELECT action FROM operations_audit").fetchone()
            self.assertEqual(logged, ("replay",))

    def test_missing_registry_falls_back_then_rollback_publishes(self) -> None:
        db = self.db
        db.ingest(self.station, "test", [Observation(self.station, ISSUE, 25)])
        digest = "a" * 64
        with db.connect() as conn:
            conn.execute("INSERT INTO model_versions(digest,dataset_digest,report_digest) VALUES (%s,%s,%s)",
                         (digest, digest, digest))
        db.change_model(self.station, "fresh", digest, "promote")
        from aq.worker import work_once

        self.assertTrue(work_once("uci_beijing_501", Path("missing")))
        fallback = db.latest(self.station, "fresh")
        assert fallback is not None
        self.assertEqual(fallback["reason"], "model_unavailable")
        db.change_model(self.station, "fresh", None, "rollback")
        self.assertTrue(work_once("uci_beijing_501", Path("missing")))
        view = db.latest(self.station, "fresh")
        assert view is not None
        self.assertEqual(view["status"], "baseline")
        self.assertEqual(view["model_version"], "baseline")

    def test_demo_read_role_cannot_write_or_read_observations(self) -> None:
        db = self.db
        db.configure_demo_reader()
        with db.connect() as conn:
            conn.execute("SET ROLE aq_reader")
            result = conn.execute("""SELECT has_table_privilege('publications','SELECT'),
                    has_table_privilege('publications','INSERT'), has_table_privilege('observations','SELECT')""")
            self.assertEqual(result.fetchone(), (True, False, False))

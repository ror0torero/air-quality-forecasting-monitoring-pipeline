"""PostgreSQL data store and at-least-once work queue."""

import hashlib
import json
import os
from dataclasses import dataclass
from datetime import datetime
from itertools import islice
from pathlib import Path
from random import uniform
from typing import Iterable, cast
from uuid import UUID, uuid4

import psycopg
from psycopg.types.json import Jsonb

from aq.domain import HOUR, STATIONS, History, Observation
from aq.registry import load_registry
from aq.replay import ISSUE, Mode, Snapshot, snapshot


def connect() -> psycopg.Connection:
    dsn = os.environ.get("AQ_DATABASE_URL")
    if not dsn:
        raise RuntimeError("AQ_DATABASE_URL is required for database operations")
    return psycopg.connect(dsn, connect_timeout=3, options="-c statement_timeout=15000 -c TimeZone=UTC")


def migrate(target: int = 2) -> None:
    if target not in (0, 1, 2):
        raise ValueError("unsupported migration target")
    sql = Path(__file__).with_name("sql")
    with connect() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(830501)")
        conn.execute("CREATE TABLE IF NOT EXISTS schema_versions (version int PRIMARY KEY)")
        current = conn.execute("SELECT COALESCE(max(version), 0) FROM schema_versions").fetchone()
        assert current is not None
        for version in range(current[0], target, -1):
            conn.execute((sql / f"{version:03d}_down.sql").read_text(encoding="utf-8"))
            conn.execute("DELETE FROM schema_versions WHERE version = %s", (version,))
        for version in range(current[0] + 1, target + 1):
            conn.execute((sql / f"{version:03d}_up.sql").read_text(encoding="utf-8"))
            conn.execute("INSERT INTO schema_versions VALUES (%s)", (version,))
        if target >= 1:
            with conn.cursor() as cursor:
                cursor.executemany("INSERT INTO stations VALUES (%s) ON CONFLICT DO NOTHING",
                                   [(station,) for station in STATIONS])


def ingest(station: str, source: str, rows: Iterable[Observation | None]) -> dict[str, int]:
    chunk = list(islice(rows, 1001))
    if station not in STATIONS or len(chunk) > 1000 or not source or len(source) > 80:
        raise ValueError("expected a known station, source name, and at most 1000 rows")
    result = {"inserted": 0, "duplicates": 0, "late": 0, "corrupt": 0}
    with connect() as conn:
        # Lock a durable station row even when the watermark has yet to be created.
        conn.execute("SELECT station FROM stations WHERE station = %s FOR UPDATE", (station,)).fetchone()
        previous = conn.execute("SELECT event_at FROM station_watermarks WHERE station = %s",
                                (station,)).fetchone()
        watermark = previous[0] if previous else None
        for row in chunk:
            if row is None or row.station != station:
                result["corrupt"] += 1
                continue
            inserted = conn.execute(
                """INSERT INTO observations(station,event_at,pm25,temperature,pressure,wind_speed)
                   VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
                (row.station, row.at, row.pm, row.temperature, row.pressure, row.wind_speed),
            ).rowcount
            result["inserted" if inserted else "duplicates"] += 1
            if inserted and watermark is not None and row.at < watermark:
                result["late"] += 1
            watermark = max(watermark, row.at) if watermark is not None else row.at
        if watermark is not None:
            conn.execute("""INSERT INTO station_watermarks VALUES (%s,%s) ON CONFLICT (station)
                            DO UPDATE SET event_at = excluded.event_at""", (station, watermark))
        conn.execute("""INSERT INTO ingestion_runs (source,row_count,inserted,duplicates,late,corrupt)
                        VALUES (%s,%s,%s,%s,%s,%s)""", (source, len(chunk), *result.values()))
    return result


def enqueue(station: str, scenario: Mode, request_id: UUID, model_digest: str | None = None) -> int:
    with connect() as conn:
        row = conn.execute(
            """INSERT INTO jobs(request_id, station, issue_at, scenario, model_digest)
               VALUES (%s,%s,%s,%s,%s) ON CONFLICT (request_id) DO NOTHING RETURNING id""",
            (request_id, station, ISSUE, scenario, model_digest),
        ).fetchone()
        if row:
            return int(row[0])
        existing = conn.execute(
            """SELECT id FROM jobs WHERE request_id=%s AND station=%s AND issue_at=%s
               AND scenario=%s AND model_digest IS NOT DISTINCT FROM %s""",
            (request_id, station, ISSUE, scenario, model_digest),
        ).fetchone()
        if existing is None:
            raise ValueError("request identifier was already used for a different job")
        return int(existing[0])


def register(folder: Path) -> str:
    manifest = (folder / "registry.json").read_bytes()
    digest = hashlib.sha256(manifest).hexdigest()
    registry = load_registry(folder / "registry.json", digest)
    evaluation = (folder / "evaluation.json").read_bytes()
    if json.loads(manifest)["dataset_sha256"] != json.loads(evaluation)["dataset_sha256"]:
        raise ValueError("evaluation references a different dataset")
    with connect() as conn:
        conn.execute("""INSERT INTO model_versions(digest,dataset_digest,report_digest)
                        VALUES (%s,%s,%s) ON CONFLICT DO NOTHING""",
                     (registry.fingerprint, json.loads(manifest)["dataset_sha256"],
                      hashlib.sha256(evaluation).hexdigest()))
    return digest


def replay_job(job: int) -> int:
    with connect() as conn:
        row = conn.execute(
            """INSERT INTO jobs(request_id,station,issue_at,scenario,model_digest,replay_of)
               SELECT %s,station,issue_at,scenario,model_digest,id FROM jobs
               WHERE id=%s AND status='dead' RETURNING id""", (uuid4(), job),
        ).fetchone()
        if row is None:
            raise ValueError("only dead-letter jobs can be replayed")
        conn.execute("INSERT INTO operations_audit(action,target) VALUES ('replay', %s)", (str(job),))
        return int(row[0])


def change_model(station: str, scenario: Mode, digest: str | None, action: str) -> int:
    if action not in ("promote", "rollback"):
        raise ValueError("unsupported model change")
    with connect() as conn:
        row = conn.execute("""INSERT INTO jobs(request_id,station,issue_at,scenario,model_digest)
            VALUES (%s,%s,%s,%s,%s) RETURNING id""", (uuid4(), station, ISSUE, scenario, digest)).fetchone()
        assert row is not None
        conn.execute("INSERT INTO operations_audit(action,target) VALUES (%s,%s)",
                     (action, f"{station}/{scenario}/{digest or 'baseline'}"))
        return int(row[0])


@dataclass(frozen=True)
class Claim:
    id: int
    token: UUID
    station: str
    issue: datetime
    scenario: Mode
    digest: str | None
    attempt: int


def claim() -> Claim | None:
    token = uuid4()
    with connect() as conn:
        conn.execute("""UPDATE jobs SET status='dead', last_error='lease_expired'
                        WHERE status='running' AND attempt=4 AND lease_until <= now()""")
        row = conn.execute(
            """WITH next_job AS (
                 SELECT id FROM jobs WHERE attempt<4 AND
                   ((status='pending' AND available_at <= now()) OR
                    (status='running' AND lease_until <= now()))
                 ORDER BY available_at,id LIMIT 1 FOR UPDATE SKIP LOCKED
               ) UPDATE jobs SET status='running', attempt=attempt+1,
                 lease_token=%s, lease_until=now()+interval '45 seconds'
               FROM next_job WHERE jobs.id=next_job.id
               RETURNING jobs.id,station,issue_at,scenario,model_digest,attempt""", (token,),
        ).fetchone()
        return Claim(row[0], token, row[1], row[2], row[3], row[4], row[5]) if row else None


def history(station: str, issue: datetime) -> History:
    with connect() as conn:
        rows = conn.execute("""SELECT event_at,pm25,temperature,pressure,wind_speed FROM observations
                            WHERE station=%s AND event_at BETWEEN %s AND %s ORDER BY event_at""",
                            (station, issue - 48 * HOUR, issue))
        return History({row[0]: Observation(station, *row) for row in rows})


def publish(job: Claim, payload: Snapshot) -> bool:
    with connect() as conn:
        locked = conn.execute("""SELECT id FROM jobs WHERE id=%s AND status='running'
                                 AND lease_token=%s AND lease_until > now() FOR UPDATE""",
                              (job.id, job.token)).fetchone()
        if locked is None:
            return False
        conn.execute("""INSERT INTO publications VALUES (%s,%s,%s,%s,%s,now())
                        ON CONFLICT (job_id) DO NOTHING""",
                     (job.id, job.station, job.issue, job.scenario, Jsonb(payload)))
        conn.execute("UPDATE jobs SET status='done', lease_token=NULL, lease_until=NULL WHERE id=%s", (job.id,))
        return True


def fail(job: Claim, error: str) -> None:
    delay = min(40, 2**job.attempt) + uniform(0, 1.0)
    with connect() as conn:
        conn.execute(
            """UPDATE jobs SET status=CASE WHEN attempt>=4 THEN 'dead' ELSE 'pending' END,
               last_error=%s, available_at=now()+%s*interval '1 second', lease_token=NULL, lease_until=NULL
               WHERE id=%s AND status='running' AND lease_token=%s""",
            (error, delay, job.id, job.token),
        )


def latest(station: str, scenario: Mode) -> Snapshot | None:
    with connect() as conn:
        row = conn.execute("""SELECT payload FROM publications WHERE station=%s AND scenario=%s
                              ORDER BY issue_at DESC, job_id DESC LIMIT 1""", (station, scenario)).fetchone()
        return cast(Snapshot, row[0]) if row else None


def build_publication(job: Claim, source: str, artifacts: Path) -> Snapshot:
    if job.issue != ISSUE:
        raise ValueError("job issue time is outside the configured replay")
    if source == "synthetic_fixture":
        if job.digest:
            raise ValueError("real model registration cannot be used with a synthetic fixture")
        return snapshot(job.station, job.scenario)
    observed = history(job.station, job.issue)
    simulated_lag = {"fresh": 0, "stale": 4, "missing": 13}[job.scenario]
    visible = History({at: row for at, row in observed.rows.items() if at <= job.issue - simulated_lag * HOUR})
    registry = None
    reason = None
    if source == "bundled_uci":
        from aq.demo import dataset

        if job.digest is not None:
            raise ValueError("the bundled UCI replay uses its bundled baseline manifest")
        registry = dataset()[1]
    elif job.digest:
        try:
            registry = load_registry(artifacts / job.digest / "registry.json", job.digest)
        except (OSError, ValueError, KeyError, ImportError):
            reason = "model_unavailable"
    return snapshot(job.station, job.scenario, visible, registry, reason)


def configure_demo_reader() -> None:
    """Create an isolated Compose-only read-only login."""
    with connect() as conn:
        conn.execute("""DO $$
        BEGIN
          IF NOT EXISTS (SELECT FROM pg_roles WHERE rolname='aq_reader') THEN
            CREATE ROLE aq_reader LOGIN PASSWORD 'aq_reader_local';
          END IF;
        END
        $$""")
        conn.execute("GRANT USAGE ON SCHEMA public TO aq_reader")
        conn.execute("GRANT SELECT ON publications TO aq_reader")


def seed_demo_observations() -> None:
    from aq.demo import dataset

    rows, _ = dataset()
    for station, observations in rows.items():
        ingest(station, "bundled_uci", observations.values())

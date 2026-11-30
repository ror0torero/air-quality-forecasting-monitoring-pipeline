"""Ingest fixture measurements into a disposable database and profile station-time reads."""

from datetime import timedelta
from time import perf_counter

from aq import db
from aq.domain import STATIONS, Observation
from aq.replay import ISSUE


def main() -> None:
    with db.connect() as conn:
        row = conn.execute("SELECT current_database()").fetchone()
        if not row or not row[0].startswith("aq_test"):
            raise ValueError("benchmark requires a fresh, disposable aq_test database")
    db.migrate()
    start = ISSUE - timedelta(hours=4000)
    inserted = 0
    begin = perf_counter()
    for station in STATIONS:
        for offset in range(0, 4001, 1000):
            rows = [
                Observation(station, start + timedelta(hours=hour), float(20 + 11 * (hour % 14)))
                for hour in range(offset, min(offset + 1000, 4001))
            ]
            inserted += db.ingest(station, "benchmark_fixture", rows)["inserted"]
    elapsed = perf_counter() - begin
    print(f"{inserted=} elapsed_seconds={elapsed:.3f} inserted_per_second={inserted / elapsed:.1f}")
    if inserted != 4001 * len(STATIONS):
        raise ValueError("benchmark database was not empty")
    with db.connect() as conn:
        conn.execute("ANALYZE observations")
        for row in conn.execute("""EXPLAIN (ANALYZE, BUFFERS) SELECT event_at,pm25 FROM observations
                                 WHERE station=%s AND event_at BETWEEN %s AND %s ORDER BY event_at""",
                                (STATIONS[0], ISSUE - timedelta(hours=48), ISSUE)):
            print(row[0])


if __name__ == "__main__":
    main()

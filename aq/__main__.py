"""Project commands. Training and administrative operations run outside HTTP."""

import argparse
import json
import logging
import os
import time
from pathlib import Path
from uuid import NAMESPACE_URL, uuid5

from aq.domain import STATIONS
from aq.source import download, load

SCENARIOS = ("fresh", "stale", "missing")
DEFAULT_DATA = Path("data/raw/uci-501.zip")


def main() -> None:
    cli = argparse.ArgumentParser(prog="python -m aq")
    commands = cli.add_subparsers(dest="command", required=True)
    preview = commands.add_parser("preview")
    preview.add_argument("--port", type=int, default=8000)
    preview.add_argument("--synthetic", action="store_true")
    for name in ("download", "validate", "ingest"):
        command = commands.add_parser(name)
        command.add_argument("archive", type=Path, nargs="?", default=DEFAULT_DATA)
    train = commands.add_parser("evaluate")
    train.add_argument("--archive", type=Path, default=DEFAULT_DATA)
    train.add_argument("--out", type=Path, required=True)
    train.add_argument("--baselines-only", action="store_true")
    migrate = commands.add_parser("migrate")
    migrate.add_argument("--target", type=int, default=2)
    commands.add_parser("demo-reader")
    seed = commands.add_parser("seed")
    seed.add_argument("--digest")
    worker = commands.add_parser("worker")
    worker.add_argument("--once", action="store_true")
    register = commands.add_parser("register")
    register.add_argument("folder", type=Path)
    inspect = commands.add_parser("inspect-jobs")
    inspect.add_argument("--status", choices=("pending", "running", "done", "dead"), default="dead")
    replay = commands.add_parser("replay-job")
    replay.add_argument("id", type=int)
    for name in ("promote", "rollback"):
        command = commands.add_parser(name)
        command.add_argument("station", choices=STATIONS)
        command.add_argument("--scenario", choices=SCENARIOS, default="fresh")
        command.add_argument("--digest", required=name == "promote")
    commands.add_parser("monitor")
    profile = commands.add_parser("explain")
    profile.add_argument("--station", choices=STATIONS, default=STATIONS[0])
    args = cli.parse_args()
    code = args.command
    if code == "preview":
        from aq.local import serve

        serve(args.port, args.synthetic)
        return
    if code == "download":
        download(args.archive)
        return
    if code == "validate":
        dataset = load(args.archive)
        print(dataset.sha256, {name: len(rows) for name, rows in dataset.rows.items()})
        return
    if code == "evaluate":
        from aq.evaluate import assess

        assess(load(args.archive), args.out, args.baselines_only)
        return
    from aq import db
    from aq.replay import ISSUE

    if code == "migrate":
        db.migrate(args.target)
    elif code == "ingest":
        dataset = load(args.archive)
        totals = dict.fromkeys(("inserted", "duplicates", "late", "corrupt"), 0)
        for station, rows in dataset.rows.items():
            values = list(rows.values())
            for start in range(0, len(values), 1000):
                result = db.ingest(station, dataset.sha256, values[start:start + 1000])
                for key, count in result.items():
                    totals[key] += count
        print(totals)
    elif code == "demo-reader":
        db.configure_demo_reader()
    elif code == "seed":
        seed_source = os.environ.get("AQ_REPLAY_SOURCE", "synthetic_fixture")
        if seed_source == "bundled_uci":
            db.seed_demo_observations()
        for station in STATIONS:
            for scenario in SCENARIOS:
                request = uuid5(NAMESPACE_URL, f"aq:{seed_source}:{station}:{scenario}:{ISSUE}:{args.digest}")
                db.enqueue(station, scenario, request, args.digest)
    elif code == "worker":
        from aq.worker import work_once

        logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")
        source = os.environ.get("AQ_REPLAY_SOURCE", "synthetic_fixture")
        if source not in ("synthetic_fixture", "uci_beijing_501", "bundled_uci"):
            cli.error("AQ_REPLAY_SOURCE must identify an available replay source")
        root = Path(os.environ.get("AQ_REGISTRY_ROOT", "artifacts/local"))
        while True:
            try:
                worked = work_once(source, root)
            except db.psycopg.OperationalError as error:
                logging.warning("database unavailable error_type=%s", type(error).__name__)
                if args.once:
                    raise
                time.sleep(3)
                continue
            if not worked and args.once:
                break
            if not worked:
                time.sleep(1)
    elif code == "register":
        print(db.register(args.folder))
    elif code == "replay-job":
        print(db.replay_job(args.id))
    elif code in ("promote", "rollback"):
        print(db.change_model(args.station, args.scenario, args.digest, code))
    elif code == "inspect-jobs":
        with db.connect() as conn:
            print(*conn.execute("""SELECT id,station,scenario,status,attempt,last_error
                FROM jobs WHERE status=%s ORDER BY id DESC LIMIT 50""", (args.status,)), sep="\n")
    elif code == "monitor":
        from aq.monitor import inspect

        print(json.dumps(inspect(), indent=2))
    elif code == "explain":
        with db.connect() as conn:
            print(*(row[0] for row in conn.execute(
                """EXPLAIN (ANALYZE, BUFFERS) SELECT event_at,pm25 FROM observations
                   WHERE station=%s AND event_at BETWEEN %s - interval '48 hours' AND %s ORDER BY event_at""",
                (args.station, ISSUE, ISSUE),
            )), sep="\n")


if __name__ == "__main__":
    main()

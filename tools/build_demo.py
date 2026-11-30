"""Bundle the small licensed replay window and its matching baseline manifest."""

import argparse
import hashlib
import json
from pathlib import Path

from aq.demo import DIRECTORY
from aq.domain import HOUR
from aq.registry import BASELINES, load_registry
from aq.replay import ISSUE
from aq.source import load


def write_json(path: Path, obj: dict) -> None:
    path.write_text(json.dumps(obj, sort_keys=True, separators=(",", ":")) + "\n", encoding="utf-8")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--archive", type=Path, default=Path("data/raw/uci-501.zip"))
    parser.add_argument("--registry", type=Path, required=True)
    parser.add_argument("--directory", type=Path, default=DIRECTORY)
    args = parser.parse_args()
    source = load(args.archive)
    model = load_registry(args.registry, digest(args.registry))
    raw = json.loads(args.registry.read_bytes())
    if raw["dataset_sha256"] != source.sha256:
        raise ValueError("baseline and source digest differ")
    if any(version.name not in BASELINES for version in model.horizons.values()):
        raise ValueError("the default replay intentionally bundles calibrated baselines only")
    records = {}
    for station, rows in source.rows.items():
        records[station] = []
        for offset in range(-48, 25):
            row = rows[ISSUE + HOUR * offset]
            records[station].append([offset, row.pm, row.temperature, row.pressure, row.wind_speed])
    args.directory.mkdir(parents=True, exist_ok=True)
    observations = args.directory / "observations.json"
    registry = args.directory / "registry.json"
    write_json(observations, {"archive_sha256": source.sha256, "issue_at": ISSUE.isoformat(), "stations": records})
    registry.write_bytes(args.registry.read_bytes())
    write_json(args.directory / "manifest.json",
               {"archive_sha256": source.sha256, "observations_sha256": digest(observations),
                "registry_sha256": digest(registry)})
    print(f"Bundled {sum(len(values) for values in records.values())} UCI observations")
    print(f"Archive SHA-256 {source.sha256}")


if __name__ == "__main__":
    main()

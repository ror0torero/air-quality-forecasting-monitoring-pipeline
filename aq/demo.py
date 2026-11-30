"""Small, digest-checked UCI extract and its calibrated baseline registry."""

import json
from datetime import datetime
from functools import lru_cache
from pathlib import Path

from aq.domain import HOUR, STATIONS, History, Observation
from aq.registry import Registry, checked_bytes, load_registry
from aq.replay import ISSUE, Mode, Snapshot, snapshot

DIRECTORY = Path(__file__).with_name("demo_data")


@lru_cache(maxsize=1)
def dataset() -> tuple[dict[str, dict[datetime, Observation]], Registry]:
    manifest = json.loads((DIRECTORY / "manifest.json").read_text(encoding="utf-8"))
    records = json.loads(checked_bytes(DIRECTORY / "observations.json", manifest["observations_sha256"]))
    if records["archive_sha256"] != manifest["archive_sha256"] or records["issue_at"] != ISSUE.isoformat():
        raise ValueError("demo observations and manifest provenance differ")
    if set(records["stations"]) != set(STATIONS):
        raise ValueError("demo station list differs from the UCI source contract")
    output: dict[str, dict[datetime, Observation]] = {}
    for station, values in records["stations"].items():
        output[station] = {}
        for offset, pm, temperature, pressure, wind in values:
            if int(offset) != offset or not -48 <= offset <= 24:
                raise ValueError("demo observation is out of bounds")
            at = ISSUE + offset * HOUR
            if at in output[station]:
                raise ValueError("duplicate demo observation")
            output[station][at] = Observation(station, at, pm, temperature, pressure, wind)
        if len(output[station]) != 73:
            raise ValueError(f"incomplete extract for {station}")
    registry = load_registry(DIRECTORY / "registry.json", manifest["registry_sha256"])
    return output, registry


def real_snapshot(station: str, scenario: Mode) -> Snapshot:
    rows, registry = dataset()
    gap = {"fresh": 0, "stale": 4, "missing": 13}[scenario]
    history = History({at: row for at, row in rows[station].items() if at <= ISSUE - gap * HOUR})
    return snapshot(station, scenario, history, registry)

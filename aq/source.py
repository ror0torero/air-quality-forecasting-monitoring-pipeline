"""Bounded local parser for the official, nested UCI download."""

import csv
import hashlib
import io
from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path
from urllib.request import urlopen
from zipfile import ZipFile

from aq.domain import BEIJING, HOUR, STATIONS, Observation

URL = "https://archive.ics.uci.edu/static/public/501/beijing+multi+site+air+quality+data.zip"
INNER = "PRSA2017_Data_20130301-20170228.zip"
FIRST = datetime(2013, 3, 1, tzinfo=BEIJING).astimezone(UTC)
END = datetime(2017, 3, 1, tzinfo=BEIJING).astimezone(UTC)
COLUMNS = (
    "No", "year", "month", "day", "hour", "PM2.5", "PM10", "SO2", "NO2", "CO",
    "O3", "TEMP", "PRES", "DEWP", "RAIN", "wd", "WSPM", "station",
)


@dataclass(frozen=True)
class Dataset:
    sha256: str
    rows: dict[str, dict[datetime, Observation]]


def download(path: Path) -> None:
    with urlopen(URL, timeout=25) as response:
        data = response.read(16 * 1024 * 1024 + 1)
    if len(data) > 16 * 1024 * 1024:
        raise ValueError("source archive exceeds download limit")
    dataset = parse(data)
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(".tmp")
    temporary.write_bytes(data)
    temporary.replace(path)
    print(f"{dataset.sha256}  {path}")


def load(path: Path) -> Dataset:
    with path.open("rb") as source:
        return parse(source.read(16 * 1024 * 1024 + 1))


def parse(data: bytes) -> Dataset:
    if len(data) > 16 * 1024 * 1024:
        raise ValueError("source archive exceeds download limit")
    with ZipFile(io.BytesIO(data)) as outer:
        members = [member for member in outer.infolist() if Path(member.filename).name == INNER]
        if len(members) > 1 or any(member.file_size > 12 * 1024 * 1024 for member in members):
            raise ValueError("invalid UCI inner archive")
        if members:
            with ZipFile(io.BytesIO(outer.read(members[0]))) as archive:
                rows = read_stations(archive)
        else:
            rows = read_stations(outer)
    return Dataset(hashlib.sha256(data).hexdigest(), rows)


def read_stations(archive: ZipFile) -> dict[str, dict[datetime, Observation]]:
    result: dict[str, dict[datetime, Observation]] = {}
    for station in STATIONS:
        name = f"PRSA_Data_{station}_20130301-20170228.csv"
        members = [item for item in archive.infolist() if Path(item.filename).name == name]
        if len(members) != 1 or members[0].file_size > 8 * 1024 * 1024:
            raise ValueError(f"invalid archive member for {station}")
        rows: dict[datetime, Observation] = {}
        with archive.open(members[0]) as raw, io.TextIOWrapper(raw, encoding="utf-8-sig") as stream:
            reader = csv.DictReader(stream)
            if tuple(reader.fieldnames or ()) != COLUMNS:
                raise ValueError(f"unexpected CSV header for {station}")
            for index, row in enumerate(reader):
                at = datetime(
                    year=int(row["year"]),
                    month=int(row["month"]),
                    day=int(row["day"]),
                    hour=int(row["hour"]),
                    tzinfo=BEIJING,
                ).astimezone(UTC)
                if row["station"] != station or at != FIRST + index * HOUR or at >= END:
                    raise ValueError(f"unexpected station or event time in {name}")
                pm, temperature, pressure, wind = [number(row[k]) for k in ("PM2.5", "TEMP", "PRES", "WSPM")]
                rows[at] = Observation(station, at, pm, temperature, pressure, wind)
        if len(rows) != (END - FIRST) // HOUR:
            raise ValueError(f"incorrect series length for {station}")
        result[station] = rows
    return result


def number(value: str) -> float | None:
    return None if value == "NA" else float(value)

"""Shared observation and feature contracts for offline training and serving."""

from bisect import bisect_right
from dataclasses import dataclass
from datetime import UTC, datetime, timedelta, timezone
from math import isfinite
from statistics import mean
from typing import Mapping

HOUR = timedelta(hours=1)
BEIJING = timezone(timedelta(hours=8), "Asia/Shanghai")
HORIZONS = (1, 6, 24)
STATIONS = (
    "Aotizhongxin", "Changping", "Dingling", "Dongsi", "Guanyuan", "Gucheng",
    "Huairou", "Nongzhanguan", "Shunyi", "Tiantan", "Wanliu", "Wanshouxigong",
)
FEATURES = (
    "pm0", "pm1", "pm3", "pm6", "pm12", "pm24", "pm48", "mean6", "mean24",
    "count6", "count24", "hour_beijing", "weekday_beijing", "month_beijing",
    "temperature", "pressure", "wind_speed",
)


@dataclass(frozen=True)
class Observation:
    station: str
    at: datetime
    pm: float | None
    temperature: float | None = None
    pressure: float | None = None
    wind_speed: float | None = None

    def __post_init__(self) -> None:
        if self.station not in STATIONS or self.at.utcoffset() != timedelta(0):
            raise ValueError("expected known station and UTC timestamp")
        if self.at.minute or self.at.second or self.at.microsecond:
            raise ValueError("observations must be aligned to UTC hours")
        for value, low, high in (
            (self.pm, 0, 100_000), (self.temperature, -100, 100),
            (self.pressure, 100, 1200), (self.wind_speed, 0, 150),
        ):
            if value is not None and (not isfinite(value) or not low <= value <= high):
                raise ValueError("measurement out of range")


def utc_hour(text: str) -> datetime:
    value = datetime.fromisoformat(text)
    if value.utcoffset() is None or value.minute or value.second or value.microsecond:
        raise ValueError("expected an offset-aware hourly time")
    return value.astimezone(UTC)


class History:
    def __init__(self, rows: Mapping[datetime, Observation]):
        self.rows = dict(rows)
        self.valid = sorted(at for at, row in rows.items() if row.pm is not None)

    def pm(self, at: datetime) -> float | None:
        row = self.rows.get(at)
        return row.pm if row else None

    def latest(self, issue: datetime) -> datetime | None:
        index = bisect_right(self.valid, issue)
        return self.valid[index - 1] if index else None

    def lags(self, issue: datetime, choices: tuple[int, ...]) -> list[float | None]:
        return [self.pm(issue - HOUR * lag) for lag in choices]

    def features(self, issue: datetime) -> tuple[float | None, ...]:
        lag_values = self.lags(issue, (0, 1, 3, 6, 12, 24, 48))
        six = [value for value in self.lags(issue, tuple(range(6))) if value is not None]
        day = [value for value in self.lags(issue, tuple(range(24))) if value is not None]
        local = issue.astimezone(BEIJING)
        current = self.rows.get(issue)
        return (
            *lag_values, mean(six) if six else None, mean(day) if day else None,
            len(six), len(day), local.hour, local.weekday(), local.month,
            current.temperature if current else None, current.pressure if current else None,
            current.wind_speed if current else None,
        )

    def baseline(self, issue: datetime, horizon: int, method: str) -> float | None:
        if horizon not in HORIZONS:
            raise ValueError("unsupported forecast horizon")
        if method == "seasonal":
            return self.pm(issue - HOUR * (24 - horizon))
        if method != "persistence":
            raise ValueError("unknown baseline")
        last = self.latest(issue)
        return self.pm(last) if last is not None else None

"""Compute bounded replay quality and drift signals when outcomes exist."""

from collections import defaultdict
from datetime import datetime
from math import sqrt
from statistics import mean
from typing import Any

from aq import db
from aq.domain import STATIONS
from aq.replay import ISSUE


def inspect() -> dict[str, Any]:
    with db.connect() as conn:
        views = conn.execute("""
            SELECT DISTINCT ON (station) station,issue_at,payload
            FROM publications WHERE scenario='fresh'
            ORDER BY station,issue_at DESC,job_id DESC
            LIMIT 12
        """).fetchall()
        readings = conn.execute("""
            SELECT station,event_at,pm25 FROM observations
            WHERE event_at BETWEEN %s - interval '48 hours' AND %s + interval '24 hours'
            AND station=ANY(%s)
        """, (ISSUE, ISSUE, list(STATIONS))).fetchall()
    measured = {(station, at): pm for station, at, pm in readings}
    errors: dict[int, list[float]] = defaultdict(list)
    covered: dict[int, list[bool]] = defaultdict(list)
    quality = {}
    for station, issue, payload in views:
        recent = [p["pm25"] for p in payload["observations"] if p["pm25"] is not None]
        earlier = [
            pm for site, at, pm in readings if site == station and
            24 < (issue-at).total_seconds()/3600 <= 48 and pm is not None
        ]
        quality[station] = {
            "source": payload["dataset"], "age_hours": payload["input_age_hours"],
            "present_in_25_hour_window": len(recent),
            "mean_shift_ug_m3": mean(recent) - mean(earlier) if recent and earlier else None,
        }
        if payload["dataset"] != "uci_beijing_501":
            continue
        for forecast in payload["forecasts"]:
            actual = measured.get((station, datetime.fromisoformat(forecast["target_at"])))
            if actual is None:
                continue
            horizon = forecast["horizon"]
            errors[horizon].append(forecast["value"] - actual)
            if forecast["lower"] is not None and forecast["upper"] is not None:
                covered[horizon].append(forecast["lower"] <= actual <= forecast["upper"])
    return {"stations": quality, "observed_outcomes": {
        str(horizon): {"count": len(values), "mae": mean(map(abs, values)),
                       "rmse": sqrt(mean(x * x for x in values)), "bias": mean(values),
                       "interval_count": len(covered[horizon]),
                       "coverage": mean(covered[horizon]) if covered[horizon] else None}
        for horizon, values in sorted(errors.items())
    }}

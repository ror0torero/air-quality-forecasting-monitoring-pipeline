"""Measure a chosen local HTTP entry point with established request bounds."""

import argparse
import json
import math
import platform
from concurrent.futures import ThreadPoolExecutor
from time import perf_counter
from urllib.request import urlopen

from aq.domain import STATIONS


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--base", default="http://127.0.0.1:8000")
    parser.add_argument("--requests", type=int, default=400)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    if not 1 <= args.requests <= 100_000 or not 1 <= args.workers <= 32:
        parser.error("requests or workers outside load-test bounds")

    def timed(index: int) -> tuple[float, bool]:
        station = STATIONS[index % len(STATIONS)]
        scenario = ("fresh", "stale", "missing")[index % 3]
        started = perf_counter()
        try:
            with urlopen(f"{args.base}/api/v1/stations/{station}/forecast?scenario={scenario}", timeout=5) as response:
                ok = json.load(response)["station"] == station
        except (OSError, ValueError, KeyError):
            ok = False
        return (perf_counter() - started) * 1000, ok

    for index in range(18):
        timed(index)
    started = perf_counter()
    with ThreadPoolExecutor(max_workers=args.workers) as executor:
        results = list(executor.map(timed, range(args.requests)))
    throughput = args.requests / (perf_counter() - started)
    latencies = sorted(elapsed for elapsed, ok in results if ok)
    print(json.dumps({
        "platform": platform.platform(), "python": platform.python_version(), "workers": args.workers,
        "requests": args.requests, "errors": args.requests - len(latencies), "requests_per_second": throughput,
        "latency_ms": {str(percentile): latencies[math.ceil(len(latencies) * percentile / 100) - 1]
                       for percentile in (50, 95, 99)} if latencies else {},
    }, indent=2))


if __name__ == "__main__":
    main()

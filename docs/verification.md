# Local verification and release gates

| Check | Evidence |
|---|---|
| Python tests | All 15 local tests passed on Python 3.12.14, including the real-data demo and learned-artifact round trip. pip check passed. They covered issue-time feature alignment, target boundaries, calibration rank, checksum rejection, replay states, HTTP response handling and the PostgreSQL suite. |
| PostgreSQL integration | Disposable PostgreSQL 18.6 on Windows. Verified forward upgrade with existing observations, downgrade setup, insert deduplication, backfill, concurrent job claim, lease fencing, retries, dead-letter replay, missing-model fallback, operational rollback, and database read-role permissions. The worker seeded 876 UCI readings and published all 36 replay views on a disposable PostgreSQL database. |
| Manual browser | Verified fresh, four-hour stale, and withheld scenarios. Confirmed forecast row counts, accessible readings table, skip-link focus and Hindi page language in a real browser. |
| Automated accessibility/browser | Isolated Edge runs against the standalone preview and Docker API verified the 360px layout, skip-link keyboard focus, station selection, stale and withheld views, Hindi, and offline refresh with the previous forecast. Hosted Playwright with axe, manual screen-reader output, and zoom checks remain pending. |
| Compose | Compose built and reached ready through the Windows Docker CLI. Loopback checks verified app health, readiness, OpenAPI, all 12 stations, real replay, stale fallback, withholding, and Prometheus metrics. Docker restart checks remain pending. |
| GitHub | The private push of v1.0.0-rc.3 is verified. Its hosted Compose job passed. The hosted dependency audit flagged the previous AnyIO, Starlette, idna, and OpenTelemetry API versions. This candidate upgrades those packages and their compatibility pins. A hosted run on the new candidate remains pending. |
| Real-data ML | The UCI archive and its 420,768 rows were verified. The four-method comparison used three rolling validation folds, independent calibration, a locked chronological test, and a held-out Dingling station. Baselines reproduced exactly within the full comparison. The registry digest and learned-artifact loading were verified. The [model comparison](model-comparison.md) documents why all horizons kept persistence. |
| Deploy | No public or staging deployment was authorized. |

## Local measurements

Environment: Windows 11 build 22621, Intel Family 6 Model 126 CPU, 8 logical processors, Python 3.13.14, PostgreSQL 18.6. Measurements cover the standalone preview, the Docker FastAPI/PostgreSQL stack, and PostgreSQL ingest on the local Windows host.

| Workload | Result |
|---|---|
| Loopback standard-library preview, 18 warm-up requests, 400 measured requests, four client workers, fresh/stale/missing synthetic stations | 394.7 requests/s. p50 8.0 ms, p95 24.1 ms, p99 30.3 ms. 0 request errors. |
| Loopback preview with bundled UCI replay, four clients, 400 requests after 18 warm-up requests | 401.3 requests/s. p50 6.7 ms, p95 26.6 ms, p99 31.2 ms. 0 errors. Python 3.12.14. |
| Docker FastAPI and PostgreSQL on loopback, bundled real replay, four client workers, 400 requests after 18 warm-up requests, training finished | 73.2 requests/s. p50 50.4 ms, p95 82.8 ms, p99 105.7 ms. 0 errors. Client Python 3.12.14. |
| PostgreSQL fixture ingest, 12 stations, 4,001 readings per station, batches of up to 1,000, one client | 48,012 inserted, 37.621 seconds, 1,276.2 inserted rows/s. All intended rows inserted. |
| EXPLAIN ANALYZE after ANALYZE, 49 hourly rows for a station | Index scan using `observations_pkey`, four shared-buffer hits, 0.076 ms execution and 2.962 ms planning. |

The benchmarks measure single-host workloads. Production capacity and concurrent ingest scaling require additional measurements. Empirical accuracy and coverage come from the chronological evaluation.

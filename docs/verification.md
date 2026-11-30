# Local verification and release gates

| Check | Evidence |
|---|---|
| Python tests | All 14 local tests passed on Python 3.13.14, including the real-data demo contract. They covered issue-time feature alignment, target boundaries, calibration rank, checksum rejection, replay states, HTTP response handling and the PostgreSQL suite. |
| PostgreSQL integration | Disposable PostgreSQL 18.6 on Windows. Verified forward upgrade with existing observations, downgrade setup, insert deduplication, backfill, concurrent job claim, lease fencing, retries, dead-letter replay, missing-model fallback, operational rollback, and database read-role permissions. The worker seeded 876 UCI readings and published all 36 replay views on a disposable PostgreSQL database. |
| Manual browser | Verified fresh, four-hour stale, and withheld scenarios. Confirmed forecast row counts, accessible readings table, skip-link focus and Hindi page language in a real browser. |
| Automated accessibility/browser | An isolated Edge run verified the 360px layout, skip-link keyboard focus, station selection, stale and withheld views, Hindi, and offline refresh with the previous forecast. Hosted Playwright with axe, manual screen-reader output, and zoom checks remain pending. |
| Compose | Configuration parses. Docker Engine access denied in this session. Fresh build, full-stack startup, container health, read role and restart behavior need a runtime check. |
| GitHub | Connected account is not the specified project owner. Repository creation, push, CI and GitHub release are pending. |
| Real-data ML | The UCI archive and its 420,768 rows were verified. The baseline experiment used three rolling validation folds, independent calibration, a locked chronological test, and a held-out Dingling station. See the baseline-results report. The learned-model comparisons and promotion still require the ML dependencies. |
| Deploy | No public or staging deployment was authorized. |

## Local measurements

Environment: Windows 11 build 22621, Intel Family 6 Model 126 CPU, 8 logical processors, Python 3.13.14, PostgreSQL 18.6. The standalone baseline preview and the PostgreSQL fixture ingest were tested locally. They measure different execution paths.

| Workload | Result |
|---|---|
| Loopback standard-library preview, 18 warm-up requests, 400 measured requests, four client workers, fresh/stale/missing synthetic stations | 394.7 requests/s. p50 8.0 ms, p95 24.1 ms, p99 30.3 ms. 0 request errors. |
| Loopback preview with bundled UCI replay, four clients, 400 requests after 18 warm-up requests | 401.3 requests/s. p50 6.7 ms, p95 26.6 ms, p99 31.2 ms. 0 errors. Python 3.12.14. |
| PostgreSQL fixture ingest, 12 stations, 4,001 readings per station, batches of up to 1,000, one client | 48,012 inserted, 37.621 seconds, 1,276.2 inserted rows/s. All intended rows inserted. |
| EXPLAIN ANALYZE after ANALYZE, 49 hourly rows for a station | Index scan using `observations_pkey`, four shared-buffer hits, 0.076 ms execution and 2.962 ms planning. |

The synthetic benchmarks give an observed single-host workload. Production capacity, concurrent ingest scaling, and FastAPI/PostgreSQL request latency require additional measurements. No empirical forecast accuracy or model coverage is claimed from these tests.

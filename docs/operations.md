# Runbook and design decisions

| Decision | Reason and consequence |
|---|---|
| PostgreSQL queue and application transactions | The database is already authoritative. Leases, attempts and job-level idempotency are durable without a separate cache or queue. Polling adds a one-second idle interval. |
| Immutable station-hour inputs | Concurrent ingests serialize per station. Duplicate keys preserve the first value. New old keys raise the late counter. Repair and explicit recompute are auditable operator work. |
| Atomic JSON snapshot | All horizons, source and freshness appear in one publication and one transaction. Query by station/scenario and latest issue/job ID. Keep old publications to audit a later rollback. |
| Historical replay | The project has a fixed issue time, deterministic fault scenarios and bounded requests. No real external runtime dependency serves traffic. |
| Browser-local last-known view | Cache just the static shell and exact station/scenario views in the browser. Display service failure, issue/input age and cache save time. No identity or third-party scripts in the dashboard. |

Monitor `/ready`, bounded HTTP counters and latency buckets at `/metrics`, worker logs with job IDs, and `python -m aq monitor`. The monitor measures available outcomes and station-level mean shifts for recent and previous windows. It treats the mean shift as a review signal. Historical replay uses a fixed issue time and intentionally simulated freshness; a live deployment would need arrival-time thresholds and alert calibration.

```powershell
python -m aq inspect-jobs --status dead
python -m aq replay-job 42
python -m aq rollback Tiantan --scenario fresh
python -m aq rollback Tiantan --scenario fresh --digest <previous-manifest-digest>
```

Confirm the newest publication and version after a worker completes the queued change. A worker polls jobs with four attempts, bounded backoff and jitter, and a 45-second lease. A stale worker cannot publish after losing its lease. A service outage retains prior publications and permits an already-cached browser view.

Use a fresh disposable database to exercise `migrate --target 1` followed by `migrate`, and take a backup before any intentional down migration on a retained data store. Reverting to version 0 deletes its application tables.

## Threat model

Data and controls cross the UCI archive, the worker and operator process, PostgreSQL, and the read-only browser. The downloader uses one fixed HTTPS origin, bounded reads and structural validation. SQL values use parameters. On the API, station membership, finite scenarios, bounded history and same-origin CSP reduce input, XSS and resource risks. There are no browser writes, uploads or authenticated admin routes. The UI assigns text through DOM text properties. The artifact loader checks SHA-256 and applies a fixed estimator allowlist. Treat the git/host-managed expected manifest digest as the trust anchor.

The loopback demo uses disposable Compose-only database credentials, and the FastAPI role can read publications only. Worker/CLI credentials must be controlled by the OS operator. Logs record route templates, status codes, timing, job IDs and exception types. External trace or error-export services are disabled. Any external deployment requires independently configured HTTPS, OAuth2/OIDC authorization for operators, managed database roles and secrets, telemetry access controls, and a sustained staging run.

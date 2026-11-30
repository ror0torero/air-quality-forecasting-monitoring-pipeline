# Air Quality Forecasting & Monitoring Pipeline

Forecast hourly PM2.5 at 12 Beijing stations at 1-, 6-, and 24-hour horizons. Students and reviewers can compare recent measurements, baseline forecasts and intervals, and see when recent data is too old for the usual forecasting method.

**Status: local release candidate.** The default demo replays a licensed UCI extract with calibrated persistence/seasonal baseline options. [Measured results](docs/model-comparison.md) compare persistence, daily seasonal, ridge regression, and histogram gradient boosting. The Docker and browser replay checks passed locally. Hosted CI, axe, and manual accessibility checks are pending. See the [verification record](docs/verification.md) and [release procedure](docs/release.md).

## Run the demo

With Python 3.12 or 3.13, run the dependency-free preview from the repository root:

```powershell
python -m aq preview
```

Open [localhost:8000](http://127.0.0.1:8000). The preview uses Python's standard library and the bundled UCI replay. Run the preview with the synthetic option to see the separate fixture. The FastAPI, PostgreSQL and worker version has its own startup command:

```powershell
docker compose up --build --wait
```

Once started, [OpenAPI](http://127.0.0.1:8000/docs) describes the typed read API. `/health` checks the process and `/ready` checks the seeded forecast view. Stop the services with `docker compose down`.

## Two-minute reviewer walkthrough

1. Choose **Tiantan** under **Monitoring station**. Read the simulated issue time, input age, three forecasts and baseline comparison. Forecast and observations are in µg/m³. At the default Tiantan replay issue, the one-hour baseline is 25 µg/m³ with a calibrated interval of 5–45 µg/m³.
2. Select **Stale readings**. The age rises to four hours and the forecasts switch to the latest-reading fallback.
3. Select **Insufficient readings**. The dashboard states why it withheld publication and leaves the forecast table empty.
4. Switch to **हिन्दी** from the language menu. Open the readings table to inspect a missing hour without relying on the chart.
5. After opening a view once and allowing the service worker to install, interrupt service and reload the same selection to exercise the saved view. Browser storage and service workers are required for offline refresh.

## Create real-data evidence

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-ml.txt
.\.venv\Scripts\python.exe -m aq download
.\.venv\Scripts\python.exe -m aq validate
.\.venv\Scripts\python.exe -m aq evaluate --baselines-only --out artifacts/local/baselines
.\.venv\Scripts\python.exe -m aq evaluate --out artifacts/local/run-001
```

On macOS/Linux use `.venv/bin/python` in place of the Windows executable. If browser download succeeds where Python cannot access the internet, put the original UCI archive at `data/raw/uci-501.zip`. Use a new output directory per run. Read `evaluation.json` for the dataset digest, partition boundaries, per-model and per-station metrics, comparison sample counts and selected methods. Compare the generated archive SHA-256 against the verified digest in the data card. See the [data card](docs/data-card.md) and [model card](docs/model-card.md).

With an empty PostgreSQL database and `AQ_DATABASE_URL` set in the operator shell, run `python -m aq migrate` then `python -m aq ingest`. For model serving, run `python -m aq register artifacts/local/run-001`, note the digest, and place that run's manifest and model files at `artifacts/local/<digest>/`. Set `AQ_REPLAY_SOURCE=uci_beijing_501` for the worker, run `python -m aq seed --digest <digest>`, and run `python -m aq worker --once`. Use `python -m uvicorn aq.api:app` with a read-only database role to view those publications. Use a separate database for full-source replay so it does not share observations or publications with the bundled demo.

## Test and benchmark

```powershell
python -m unittest discover -s tests -v
python -m tools.benchmark --base http://127.0.0.1:8000 --requests 400 --workers 4
npm install --ignore-scripts
npx playwright install chromium
npm test
```

For PostgreSQL integration tests set `AQ_TEST_POSTGRES=1` and `AQ_DATABASE_URL` to a disposable database named with the `aq_test` prefix, then run the same test command. The suite resets the app schema between integration tests. For DB throughput and EXPLAIN, set `AQ_DATABASE_URL` to a fresh disposable database with that prefix and run `python -m tools.benchmark_db`.

Local synthetic evidence includes 394.7 preview requests/s at 24.1 ms p95 with zero errors over 400 requests, and 48,012 PostgreSQL inserts at 1,276 rows/s. See the [conditions and outstanding checks](docs/verification.md).

## Architecture

```mermaid
flowchart TD
  Archive["UCI archive"] --> Import["Validate and ingest"]
  Archive --> Train["Backtest and calibrate"]
  Import --> PG["PostgreSQL"]
  Train --> Manifest["Digest-verified manifest"]
  PG --> Worker["Forecast worker"]
  Manifest --> Worker
  Worker --> PG
  PG --> API["Read-only FastAPI"]
  API --> Browser["Station dashboard"]
```

```mermaid
sequenceDiagram
  participant W as Worker
  participant P as PostgreSQL
  participant A as API
  participant B as Browser
  W->>P: Claim job and lease token
  P-->>W: Issue time and model version
  W->>P: Commit all horizons and mark done
  B->>A: Read station and scenario
  A->>P: Read published snapshot
  P-->>A: Forecast and status
  A-->>B: Bounded snapshot
  alt Service unavailable on a later refresh
    B->>B: Show cached snapshot and saved time
  end
```

Read the [runbook and design decisions](docs/operations.md) for retries, backfill, model rollback and scope of local identity controls. The [placement evidence map](docs/placement.md) links project claims to entry-level roles and implementation. Rohan set the project scope and requirements. Codex implemented and performed the recorded build-session checks.

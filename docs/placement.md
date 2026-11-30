# Placement evidence

Checked November 30, 2026. Use the project terms that match the role and tie them to work you have reproduced and can explain.

| Role signal | Evidence in this repository | Posting |
|---|---|---|
| Environmental data science and applied ML: spatio-temporal features, backtesting and error analysis | aq/domain.py, aq/evaluate.py, docs/model-card.md. Four-model and held-out-station results are in docs/model-comparison.md. | [Ambee Data Scientist, Bengaluru](https://nextraise.ai/jobs/data-scientist-at-ambee-68426703dca2) |
| New-grad ML engineering: offline evaluation and monitoring | aq/evaluate.py and aq/monitor.py. Reproduced real-data baseline evaluation and local replay observability. | [Quora Machine Learning Engineer, New Grad](https://jobs.ashbyhq.com/quora/40659fe7-545e-4b08-b6d7-2567b18b9ed3) |
| Associate backend: Python, relational modeling, containers, CI | aq/api.py, aq/db.py, tests/test_postgres.py, Dockerfile and .github/workflows/validate.yml. Container behavior is verified locally. Hosted CI remains pending. | [PwC Backend Engineering Python Associate](https://in.linkedin.com/jobs/view/full-stack-python-associate-at-pwc-acceleration-center-india-4480039063) |
| Software engineering: typed Python REST services and pipeline delivery | aq/api.py, versioned routes and Compose configuration. | [Cyncly Software Engineer](https://fa-ewdg-saasfaprod1.fa.ocs.oraclecloud.com/hcmUI/CandidateExperience/en/sites/CX_1/job/2472) |

## Resume wording after you reproduce and review the work

- **Applied ML.** Specified a PM2.5 forecasting pipeline and used Codex to implement horizon-aware rolling backtests and separate uncertainty calibration. Gradient boosting reduced 24-hour locked-test MAE from 73.28 to 62.62 µg/m³ across 45,837 forecasts. The pipeline kept persistence after the candidate missed the interval-coverage requirement.
- **Backend.** Designed the portfolio scope and verified a PostgreSQL-backed replay pipeline with idempotent ingestion, leased retries, and model rollback. The local synthetic ingest benchmark processed 48,012 rows at 1,276 rows/s.
- **Demo and quality.** Reviewed an English/Hindi station dashboard with explicit stale and withheld forecast states. The loopback preview handled 400 synthetic requests with zero errors and a 24.1 ms p95.

Use the latter statements after personally verifying the specific results. On a resume, use standard headings and a single column. Keep plain-text contact details in the document body and verify PDF text is selectable. Follow the employer's required file format. [Greenhouse resume parsing guidance](https://support.greenhouse.io/hc/en-us/articles/200989175-Unsuccessful-resume-parse)

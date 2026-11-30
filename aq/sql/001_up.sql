CREATE TABLE stations (station text PRIMARY KEY);
CREATE TABLE observations (
    station text NOT NULL REFERENCES stations,
    event_at timestamptz NOT NULL CHECK (event_at = date_trunc('hour', event_at, 'UTC')),
    ingested_at timestamptz NOT NULL DEFAULT now(),
    pm25 double precision CHECK (pm25 BETWEEN 0 AND 100000),
    temperature double precision CHECK (temperature BETWEEN -100 AND 100),
    pressure double precision CHECK (pressure BETWEEN 100 AND 1200),
    wind_speed double precision CHECK (wind_speed BETWEEN 0 AND 150),
    PRIMARY KEY (station, event_at)
);
CREATE TABLE station_watermarks (
    station text PRIMARY KEY REFERENCES stations,
    event_at timestamptz NOT NULL
);
CREATE TABLE ingestion_runs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    source text NOT NULL,
    row_count integer NOT NULL,
    inserted integer NOT NULL,
    duplicates integer NOT NULL,
    late integer NOT NULL,
    corrupt integer NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE model_versions (
    digest text PRIMARY KEY CHECK (digest ~ '^[0-9a-f]{64}$'),
    dataset_digest text NOT NULL CHECK (dataset_digest ~ '^[0-9a-f]{64}$'),
    report_digest text NOT NULL CHECK (report_digest ~ '^[0-9a-f]{64}$'),
    registered_at timestamptz NOT NULL DEFAULT now()
);
CREATE TABLE jobs (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    request_id uuid UNIQUE NOT NULL,
    station text NOT NULL REFERENCES stations,
    issue_at timestamptz NOT NULL CHECK (issue_at = date_trunc('hour', issue_at, 'UTC')),
    scenario text NOT NULL CHECK (scenario IN ('fresh', 'stale', 'missing')),
    model_digest text REFERENCES model_versions,
    status text NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'running', 'done', 'dead')),
    attempt integer NOT NULL DEFAULT 0 CHECK (attempt BETWEEN 0 AND 4),
    available_at timestamptz NOT NULL DEFAULT now(),
    lease_token uuid,
    lease_until timestamptz,
    last_error text,
    replay_of bigint REFERENCES jobs,
    CHECK (status <> 'running' OR (lease_token IS NOT NULL AND lease_until IS NOT NULL))
);
CREATE INDEX jobs_due ON jobs (available_at, id) WHERE status = 'pending';
CREATE INDEX jobs_expiring ON jobs (lease_until, id) WHERE status = 'running';
CREATE TABLE publications (
    job_id bigint PRIMARY KEY REFERENCES jobs,
    station text NOT NULL REFERENCES stations,
    issue_at timestamptz NOT NULL,
    scenario text NOT NULL CHECK (scenario IN ('fresh', 'stale', 'missing')),
    payload jsonb NOT NULL CHECK (jsonb_typeof(payload) = 'object'),
    published_at timestamptz NOT NULL DEFAULT now()
);
CREATE INDEX publications_station_replay ON publications (station, scenario, issue_at DESC, job_id DESC);

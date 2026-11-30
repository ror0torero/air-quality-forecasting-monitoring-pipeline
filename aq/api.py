"""Read-only, typed HTTP API for forecast publications."""

import logging
from pathlib import Path
from time import perf_counter
from typing import Annotated
from uuid import uuid4

from fastapi import FastAPI, HTTPException, Query, Request, Response
from fastapi.staticfiles import StaticFiles
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

from aq.domain import STATIONS
from aq.replay import Mode, Snapshot
from aq.service import make_store
from aq.telemetry import span

STATIC = Path(__file__).with_name("static")
app = FastAPI(title="Beijing Air Quality", version="1.0-rc", redoc_url=None)
log = logging.getLogger("uvicorn.error")
requests = Counter("aq_http_requests", "Completed HTTP requests", ["route", "status"])
latency = Histogram("aq_http_duration_seconds", "Request duration", ["route"])
forecasts = Counter("aq_forecast_reads", "Forecast view reads by publication status", ["status"])
store = make_store()


@app.middleware("http")
async def observe(request: Request, call_next):
    started = perf_counter()
    request_id = uuid4().hex
    with span(__name__, "http.request") as trace_span:
        response = await call_next(request)
        route = getattr(request.scope.get("route"), "path", "unknown")
        if trace_span is not None:
            trace_span.set_attribute("http.route", route)
            trace_span.set_attribute("http.response.status_code", response.status_code)
    elapsed = perf_counter() - started
    requests.labels(route, response.status_code).inc()
    latency.labels(route).observe(elapsed)
    log.info("request_id=%s route=%s status=%d duration_ms=%.2f",
             request_id, route, response.status_code, elapsed * 1000)
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["Referrer-Policy"] = "no-referrer"
    response.headers["X-Frame-Options"] = "DENY"
    if not request.url.path.startswith(("/docs", "/openapi.json")):
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; base-uri 'none'; frame-ancestors 'none'; object-src 'none'; form-action 'none'"
        )
    if request.url.path.startswith("/api/"):
        response.headers["Cache-Control"] = "no-store"
    return response


@app.get("/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


@app.get("/ready")
def ready() -> dict[str, str]:
    try:
        if store(STATIONS[0], "fresh") is None:
            raise RuntimeError("publication missing")
    except Exception as error:
        raise HTTPException(503, "Forecast publications unavailable") from error
    return {"status": "ready"}


@app.get("/metrics", include_in_schema=False)
def metrics() -> Response:
    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)


@app.get("/api/v1/stations")
def stations() -> dict[str, tuple[str, ...]]:
    return {"stations": STATIONS}


@app.get("/api/v1/stations/{station}/forecast", response_model=Snapshot)
def forecast(
    station: str,
    scenario: Annotated[Mode, Query(description="Fixed replay data-availability scenario")] = "fresh",
) -> Snapshot:
    if station not in STATIONS:
        raise HTTPException(404, "Unknown station")
    try:
        view = store(station, scenario)
    except Exception as error:
        log.warning("publication read failed error_type=%s", type(error).__name__)
        raise HTTPException(503, "Forecast publications unavailable") from error
    if view is None:
        raise HTTPException(503, "Forecast publication pending")
    forecasts.labels(view["status"]).inc()
    return view


app.mount("/", StaticFiles(directory=STATIC, html=True), name="dashboard")

"""Lease a bounded job and complete it with a fenced, atomic commit."""

import logging
from pathlib import Path

from aq import db
from aq.telemetry import span

log = logging.getLogger(__name__)


def work_once(source: str, artifacts: Path) -> bool:
    with span(__name__, "worker.claim"):
        job = db.claim()
    if job is None:
        return False
    with span(__name__, "worker.forecast") as trace_span:
        if trace_span is not None:
            trace_span.set_attribute("aq.job.attempt", job.attempt)
        try:
            payload = db.build_publication(job, source, artifacts)
            with span(__name__, "worker.publish"):
                if db.publish(job, payload):
                    log.info("job id=%d attempt=%d status=%s", job.id, job.attempt, payload["status"])
        except Exception as exc:
            log.warning("job id=%d attempt=%d error_type=%s", job.id, job.attempt, type(exc).__name__)
            db.fail(job, type(exc).__name__)
    return True

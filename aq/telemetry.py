"""In-process tracing for the installed application. Export is disabled by default."""

from contextlib import nullcontext
from functools import lru_cache
from typing import Any


@lru_cache(maxsize=1)
def provider() -> Any:
    try:
        from opentelemetry.sdk.trace import TracerProvider
    except ImportError:
        return None
    return TracerProvider()


def span(component: str, name: str) -> Any:
    tracing = provider()
    if tracing is None:
        return nullcontext()
    return tracing.get_tracer(component).start_as_current_span(name)

"""Demo and database stores behind the same request contract."""

import os
from typing import Callable

from aq.demo import real_snapshot
from aq.replay import Mode, Snapshot, snapshot


def make_store() -> Callable[[str, Mode], Snapshot | None]:
    if os.environ.get("AQ_DATABASE_URL"):
        from aq.db import latest

        return latest
    return snapshot if os.environ.get("AQ_REPLAY_SOURCE") == "synthetic_fixture" else real_snapshot

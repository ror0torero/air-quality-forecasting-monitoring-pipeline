"""Dependency-free loopback preview using the exact synthetic replay contract."""

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from typing import cast
from urllib.parse import parse_qs, urlsplit

from aq.domain import STATIONS
from aq.replay import Mode, Snapshot, snapshot

STATIC = Path(__file__).with_name("static")
ASSETS = {
    "/": ("index.html", "text/html"), "/app.js": ("app.js", "text/javascript"),
    "/styles.css": ("styles.css", "text/css"), "/sw.js": ("sw.js", "text/javascript"),
}


class Preview(BaseHTTPRequestHandler):
    @staticmethod
    def store(station: str, scenario: Mode) -> Snapshot:
        return snapshot(station, scenario)

    def send_data(self, body: bytes, media: str, status: int = HTTPStatus.OK) -> None:
        self.send_response(status)
        self.send_header("Content-Type", f"{media}; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Referrer-Policy", "no-referrer")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(body)

    def json(self, obj: object, status: int = HTTPStatus.OK) -> None:
        self.send_data(json.dumps(obj, ensure_ascii=False).encode(), "application/json", status)

    def do_GET(self) -> None:
        url = urlsplit(self.path)
        if url.path in ASSETS:
            file, media = ASSETS[url.path]
            self.send_data((STATIC / file).read_bytes(), media)
        elif url.path in ("/health", "/ready"):
            self.json({"status": "ready" if url.path == "/ready" else "ok"})
        elif url.path == "/api/v1/stations":
            self.json({"stations": STATIONS})
        elif url.path.startswith("/api/v1/stations/") and url.path.endswith("/forecast"):
            self.forecast(url.path.split("/")[4], url.query)
        else:
            self.json({"detail": "Not found"}, HTTPStatus.NOT_FOUND)

    def forecast(self, station: str, query: str) -> None:
        try:
            options = parse_qs(query, max_num_fields=4)
        except ValueError:
            self.json({"detail": "Too many query fields"}, HTTPStatus.BAD_REQUEST)
            return
        scenario = options.get("scenario", ["fresh"])
        if station not in STATIONS:
            self.json({"detail": "Unknown station"}, HTTPStatus.NOT_FOUND)
        elif len(scenario) != 1 or scenario[0] not in ("fresh", "stale", "missing"):
            self.json({"detail": "Unknown scenario"}, HTTPStatus.UNPROCESSABLE_ENTITY)
        else:
            self.json(self.store(station, cast(Mode, scenario[0])))

    def log_message(self, fmt: str, *args: object) -> None:
        # This preview has no request telemetry. Use FastAPI for measured service metrics.
        pass


def serve(port: int, synthetic: bool = False) -> None:
    from aq.demo import dataset, real_snapshot

    class LicensedReplay(Preview):
        @staticmethod
        def store(station: str, scenario: Mode) -> Snapshot:
            return real_snapshot(station, scenario)

    if not synthetic:
        dataset()
    handler = Preview if synthetic else LicensedReplay
    with ThreadingHTTPServer(("127.0.0.1", port), handler) as server:
        print(f"Historical replay at http://127.0.0.1:{port}", flush=True)
        server.serve_forever()

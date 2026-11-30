import json
from threading import Thread
from unittest import TestCase
from urllib.error import HTTPError
from urllib.request import urlopen

from aq.local import Preview, ThreadingHTTPServer


class PreviewTests(TestCase):
    def test_loopback_assets_and_bounded_api(self) -> None:
        with ThreadingHTTPServer(("127.0.0.1", 0), Preview) as server:
            thread = Thread(target=server.serve_forever)
            thread.start()
            try:
                base = f"http://127.0.0.1:{server.server_port}"
                with urlopen(base + "/", timeout=3) as response:
                    self.assertIn(b"forecast-cards", response.read())
                    self.assertIn("default-src 'self'", response.headers["Content-Security-Policy"])
                route = base + "/api/v1/stations/Aotizhongxin/forecast"
                with urlopen(route + "?scenario=missing", timeout=3) as response:
                    payload = json.load(response)
                    self.assertEqual(payload["status"], "withheld")
                    self.assertEqual(payload["forecasts"], [])
                with self.assertRaises(HTTPError) as error:
                    urlopen(route + "?scenario=other", timeout=3)
                self.assertEqual(error.exception.code, 422)
                error.exception.close()
            finally:
                server.shutdown()
                thread.join()

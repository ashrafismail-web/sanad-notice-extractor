"""HTTP API (standard library only) for API.market-style listing.

Endpoints: GET /health, POST /v1/extract  {"text": ..., "reference_date": ...}
Optional shared-secret header check via SANAD_API_KEY env var (the listing
gateway normally injects its own key/metering in front of this service).
No request bodies are logged or stored.
Run: PYTHONPATH=src python3 -m sanad_notice.server [port]
"""
from __future__ import annotations

import json
import os
import sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .extractor import extract_notice

API_KEY = os.environ.get("SANAD_API_KEY", "")


class Handler(BaseHTTPRequestHandler):
    def _send(self, code: int, payload: dict) -> None:
        body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        if self.path.rstrip("/") in ("", "/health"):
            self._send(200, {"status": "ok", "service": "sanad-notice-extractor",
                             "version": "0.1.0"})
        else:
            self._send(404, {"error": "not_found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path.rstrip("/") != "/v1/extract":
            self._send(404, {"error": "not_found"})
            return
        if API_KEY and self.headers.get("X-API-Key") != API_KEY:
            self._send(401, {"error": "unauthorized"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            if length <= 0 or length > 65536:
                raise ValueError("invalid body size")
            payload = json.loads(self.rfile.read(length).decode("utf-8"))
            result = extract_notice(
                payload.get("text", ""),
                reference_date=payload.get("reference_date"),
                locale=payload.get("locale", "ar"))
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self._send(400, {"error": str(exc)})
            return
        self._send(200, result)

    def log_message(self, *args) -> None:  # silence: never log notice text
        pass


def main() -> None:
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()


if __name__ == "__main__":
    main()

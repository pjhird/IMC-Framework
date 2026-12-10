"""Phase 2 review UI: a local web page for approving, editing or rejecting the
pitches in output/review_queue.json. Standard library only.

    python review_server.py                 # http://127.0.0.1:8765
    python review_server.py --port 9000 --queue path/to/queue.json

It never sends anything: approving only marks a pitch approved. Sending is
phase 3. The server listens on 127.0.0.1 only and accepts JSON requests from
its own page, so other websites can't drive it.
"""
from __future__ import annotations

import argparse
import json
from functools import partial
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import unquote

from pipeline.review import ReviewError, load_queue, review

ROOT = Path(__file__).parent
PAGE = ROOT / "review_ui/index.html"
MAX_BODY = 256 * 1024


class Handler(BaseHTTPRequestHandler):
    def __init__(self, *args, queue_path: Path, **kwargs):
        self.queue_path = queue_path
        super().__init__(*args, **kwargs)

    # ---- helpers ----
    def _send(self, status: int, body: bytes, ctype: str) -> None:
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; style-src 'self' 'unsafe-inline'; "
                         "script-src 'self' 'unsafe-inline'")
        self.end_headers()
        self.wfile.write(body)

    def _json(self, status: int, data) -> None:
        self._send(status, json.dumps(data).encode(), "application/json")

    def _host_ok(self) -> bool:
        # Blocks DNS-rebinding: only answer requests addressed to this machine.
        host = (self.headers.get("Host") or "").rsplit(":", 1)[0].strip("[]")
        return host in {"127.0.0.1", "localhost", "::1"}

    def log_message(self, fmt, *args):  # quieter console
        pass

    # ---- routes ----
    def do_GET(self):
        if not self._host_ok():
            return self._json(HTTPStatus.FORBIDDEN, {"error": "Forbidden host"})
        if self.path in ("/", "/index.html"):
            return self._send(HTTPStatus.OK, PAGE.read_bytes(), "text/html; charset=utf-8")
        if self.path == "/api/queue":
            return self._json(HTTPStatus.OK, load_queue(self.queue_path))
        self._json(HTTPStatus.NOT_FOUND, {"error": "Not found"})

    def do_POST(self):
        if not self._host_ok():
            return self._json(HTTPStatus.FORBIDDEN, {"error": "Forbidden host"})
        # A JSON content type forces a CORS preflight, which this server never
        # answers, so a page on another site cannot post here.
        if not (self.headers.get("Content-Type") or "").startswith("application/json"):
            return self._json(HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
                              {"error": "Expected application/json"})
        prefix = "/api/pitches/"
        if not self.path.startswith(prefix):
            return self._json(HTTPStatus.NOT_FOUND, {"error": "Not found"})
        length = int(self.headers.get("Content-Length") or 0)
        if length > MAX_BODY:
            return self._json(HTTPStatus.REQUEST_ENTITY_TOO_LARGE, {"error": "Too large"})
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
            if not isinstance(data, dict):
                raise ValueError
        except ValueError:
            return self._json(HTTPStatus.BAD_REQUEST, {"error": "Invalid JSON"})
        key = unquote(self.path[len(prefix):])
        try:
            entry = review(self.queue_path, key, str(data.get("action", "")),
                           str(data.get("reviewer", "")),
                           subject=data.get("subject"), body=data.get("body"),
                           note=str(data.get("note", "")))
        except ReviewError as e:
            return self._json(HTTPStatus.CONFLICT, {"error": str(e)})
        self._json(HTTPStatus.OK, entry)


def make_server(queue_path: Path, port: int = 8765) -> ThreadingHTTPServer:
    return ThreadingHTTPServer(("127.0.0.1", port), partial(Handler, queue_path=queue_path))


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--queue", type=Path, default=ROOT / "output/review_queue.json")
    args = ap.parse_args()
    server = make_server(args.queue, args.port)
    print(f"Review UI: http://127.0.0.1:{server.server_port}  (queue: {args.queue})")
    print("Nothing is sent from here; approving only marks a pitch approved. Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass


if __name__ == "__main__":
    main()

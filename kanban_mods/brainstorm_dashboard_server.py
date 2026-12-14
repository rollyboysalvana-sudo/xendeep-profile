#!/usr/bin/env python3
"""
brainstorm_dashboard_server.py — serve brainstorm_dashboard.html on :8090

Stdlib ThreadingHTTPServer only (no external deps):
- GET /            -> generated HTML (regenerated on demand if missing/stale)
- GET /api/swarm   -> proxy to board :8081 /api/swarm (CORS bypass when opened
                      via http://localhost:8090, since same-origin fetch works)
- GET /health      -> liveness

Run: python3 brainstorm_dashboard_server.py
"""
import json
import os
import sys
import threading
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
HTML = os.path.join(BASE, "brainstorm_dashboard.html")
GEN = os.path.join(BASE, "gen_brainstorm_dashboard.py")
BOARD_SWARM = "http://localhost:8081/api/swarm"
PORT = int(os.environ.get("BX_DASH_PORT", "8090"))

_lock = threading.Lock()


def ensure_html():
    """Regenerate HTML if missing (cheap: small static snapshot)."""
    if os.path.exists(HTML):
        return True
    with _lock:
        if os.path.exists(HTML):
            return True
        try:
            sys.path.insert(0, BASE)
            import importlib.util
            spec = importlib.util.spec_from_file_location("gen_bx_dash", GEN)
            mod = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(mod)
            mod.main()
            return os.path.exists(HTML)
        except Exception as e:
            print(f"[bx-dash] failed to generate HTML: {e}", file=sys.stderr)
            return False


def proxy_swarm():
    try:
        req = urllib.request.Request(BOARD_SWARM, headers={"User-Agent": "bx-dashboard/8090"})
        with urllib.request.urlopen(req, timeout=6) as r:
            return r.read()
    except Exception:
        return None


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep stdout quiet-ish
        sys.stderr.write("[bx-dash] " + (fmt % args) + "\n")

    def _send(self, body: bytes, ctype: str, status: int = 200):
        self.send_response(status)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(body)))
        self.send_header("Access-Control-Allow-Origin", "*")
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        path = self.path.split("?", 1)[0]
        if path in ("/", "/index.html"):
            if ensure_html():
                with open(HTML, "rb") as f:
                    self._send(f.read(), "text/html; charset=utf-8")
            else:
                self._send(b"brainstorm_dashboard.html missing and generation failed", "text/plain", 500)
        elif path == "/api/swarm":
            body = proxy_swarm()
            if body is not None:
                self._send(body, "application/json")
            else:
                self._send(
                    json.dumps({"error": "upstream board :8081 unreachable", "kpi": {}}).encode(),
                    "application/json", 502)
        elif path == "/health":
            self._send(json.dumps({
                "ok": True,
                "html": os.path.exists(HTML),
                "board_reachable": proxy_swarm() is not None,
            }).encode(), "application/json")
        else:
            self._send(b"not found", "text/plain", 404)


def main():
    ensure_html()
    srv = ThreadingHTTPServer(("0.0.0.0", PORT), Handler)
    print(f"[bx-dash] serving {HTML} on http://localhost:{PORT}  (proxy /api/swarm -> :8081)")
    srv.serve_forever()


if __name__ == "__main__":
    main()

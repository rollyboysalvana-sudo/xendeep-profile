#!/usr/bin/env python3
"""
Multi-gateway ringan — tiruan elemen inti 9router ("satu token masuk -> nyalurin ke banyak
provider, round-robin + auto-fallback") tanpa semua bloat (dashboard, DB, tunnel, UI combos).

Digunakan saat mau mengganti 9router dengan versi minimal, atau mau prototyping kombinasi
provider sendiri. Stdlib-only (http.server + urllib) — tidak butuh FastAPI/uvicorn/PyYAML.

Endpoints:
  GET  /v1/models            daftar model dari pool upstream
  POST /v1/chat/completions  kompatibel OpenAI chat
  GET  /health               healthcheck + status pool

Config: <dir>/config.json
Auth:   header Authorization: Bearer <gateway_key> (dari config.json)
Usage:  dicatat ke usage.log per request.

Cara pakai:
  cp gw.py config.json <target-dir>/
  # edit config.json -> isi upstreams (name, base_url, api_key, model)
  python gw.py            # jalan di 127.0.0.1:PORT
"""
import json, os, time, threading, logging, urllib.request, urllib.error
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE = os.path.dirname(os.path.abspath(__file__))
LOG = logging.getLogger("gw")
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s")

# ---------- state ----------
_lock = threading.Lock()
_upstreams = []   # list of dicts
_rr = 0           # round-robin pointer
_gateway_key = ""


def load_config():
    global _gateway_key
    with open(os.path.join(BASE, "config.json")) as f:
        cfg = json.load(f)
    _gateway_key = cfg.get("gateway_key", "")
    us = []
    for u in cfg.get("upstreams", []):
        if u.get("enabled", True):
            us.append({
                "name": u["name"],
                "base": u["base_url"].rstrip("/"),
                "api_key": u["api_key"],
                "model": u.get("model"),
            })
    return us


def setup():
    global _upstreams
    _upstreams = load_config()
    LOG.info("%d upstream aktif: %s", len(_upstreams),
             ", ".join(u["name"] for u in _upstreams))


# ---------- forwarding ----------
def call_upstream(u, body):
    """Kirim chat request ke satu upstream. Return (status, payload_dict)."""
    model = u["model"] or body.get("model", "default")
    payload = dict(body)
    payload["model"] = model
    data = json.dumps(payload).encode()
    url = f"{u['base']}/chat/completions"
    req = urllib.request.Request(
        url, data=data,
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {u['api_key']}"},
        method="POST")
    try:
        with urllib.request.urlopen(req, timeout=120) as resp:
            return resp.status, json.loads(resp.read().decode())
    except urllib.error.HTTPError as e:
        try:
            err = json.loads(e.read().decode())
        except Exception:
            err = {"message": e.reason}
        return e.code, err
    except Exception as e:
        return 502, {"error": {"message": str(e)}}


def inference(body, gate_key_used):
    """Round-robin + failover. Return (status, payload, used_upstream)."""
    global _rr
    n = len(_upstreams)
    with _lock:
        start = _rr
        order = [(_rr + i) % n for i in range(n)]   # mulai dari pointer, muter maju
        _rr = (_rr + 1) % n                          # next request mulai dari provider berikutnya
    for idx in order:
        u = _upstreams[idx]
        st, payload = call_upstream(u, body)
        log_usage(u, body, st, gate_key_used)
        if st < 300:
            return st, payload, u
    # semua gagal -> kembalikan error terakhir
    return st, payload, None


def log_usage(u, body, status, gate_key_used):
    ts = time.strftime("%Y-%m-%d %H:%M:%S")
    model = body.get("model", "-")
    line = (f"{ts} | status={status} | gateway_key={str(gate_key_used)[:6]} "
            f"| upstream={u['name']} | model={model}\n")
    with _lock:
        with open(os.path.join(BASE, "usage.log"), "a") as f:
            f.write(line)


# ---------- HTTP ----------
class Handler(BaseHTTPRequestHandler):
    protocol_version = "HTTP/1.1"

    def _read_body(self):
        ln = int(self.headers.get("Content-Length", 0))
        return json.loads(self.rfile.read(ln).decode() or "{}") if ln else {}

    def _auth(self):
        h = self.headers.get("Authorization", "")
        key = h[len("Bearer "):] if h.lower().startswith("bearer ") else ""
        if _gateway_key and key != _gateway_key:
            self._send(401, {"error": {"message": "Invalid API key",
                                       "type": "authentication_error"}})
            return None
        return key

    def _send(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        key = self._auth()
        if key is None:
            return
        if self.path == "/v1/models":
            models = [{"id": u["model"] or u["name"], "object": "model",
                       "owned_by": u["name"]} for u in _upstreams]
            self._send(200, {"object": "list", "data": models})
        elif self.path == "/health":
            self._send(200, {"status": "ok", "upstreams": len(_upstreams),
                             "pool": [u["name"] for u in _upstreams]})
        else:
            self._send(404, {"error": {"message": "not found"}})

    def do_POST(self):
        key = self._auth()
        if key is None:
            return
        if self.path != "/v1/chat/completions":
            self._send(404, {"error": {"message": "not found"}})
            return
        try:
            body = self._read_body()
        except Exception as e:
            self._send(400, {"error": {"message": f"bad json: {e}"}})
            return
        st, payload, used = inference(body, key)
        self._send(200 if used else st, payload)

    def log_message(self, fmt, *args):
        pass  # surplus stdout


def main():
    setup()
    cfg = json.load(open(os.path.join(BASE, "config.json")))
    port = cfg.get("port", 20129)
    srv = ThreadingHTTPServer(("127.0.0.1", port), Handler)
    LOG.info("multi-gateway up di 127.0.0.1:%d (%d upstream)", port, len(_upstreams))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        LOG.info("shutdown")


if __name__ == "__main__":
    main()

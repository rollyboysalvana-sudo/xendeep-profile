#!/usr/bin/env python3
"""OMR-native: named combo `cron-xendeep` (deterministik, OMR routing+fallback sendiri).
Import-aman: fungsi `post()` & `probe()` dipakai healer/preflight TANPA side-effect print.
Jalankan langsung (python3 omr_cron_combo.py) baru nge-print + auto upsert + probe."""
import json, sys, urllib.request, urllib.error, time, yaml

BASE = "http://localhost:20128"
CFG = "/root/.hermes/profiles/xendeep/config.yaml"
NAME = "cron-xendeep"

COMBO = {
    "name": NAME,
    "strategy": "priority",
    "context_limit": 32768,  # cap biar ga kena 402 premium (limit kredit openrouter kecil)
    "models": [
        {"id": "cx-agnes", "model": "agnes/agnes-2.5-flash", "providerId": "agnes", "weight": 100},
        {"id": "cx-kimi", "model": "cloudflare-playground/moonshotai/kimi-k2.7-code",
         "providerId": "cloudflare-playground", "weight": 50},
        {"id": "cx-dsk", "model": "deepseek/deepseek-v3.2", "providerId": "openrouter", "weight": 10},
    ],
}

def _key() -> str:
    return next(p.get("api_key") for p in yaml.safe_load(open(CFG)).get("custom_providers", [])
                if "omni" in str(p.get("name", "")).lower()).strip().strip('"')

def post() -> dict:
    """Upsert combo ke OMR (POST /api/combos). Idempoten: 'already exists' bukan error fatal."""
    r = urllib.request.Request(f"{BASE}/api/combos", data=json.dumps(COMBO).encode(),
        headers={"Authorization": f"Bearer {_key()}", "Content-Type": "application/json"}, method="POST")
    try:
        with urllib.request.urlopen(r, timeout=15) as x: return json.loads(x.read().decode())
    except urllib.error.HTTPError as e: return json.loads(e.read().decode())

def probe(model: str, mx: int = 20, t: int = 70):
    """(status_code, detail). 200 = combo/model hidup & bisa di-route live."""
    r = urllib.request.Request(f"{BASE}/v1/chat/completions",
        data=json.dumps({"model": model, "messages": [{"role": "user", "content": "ping"}],
                         "max_tokens": mx, "stream": False}).encode(),
        headers={"Authorization": f"Bearer {_key()}", "Content-Type": "application/json"})
    t0 = time.time()
    try:
        with urllib.request.urlopen(r, timeout=t) as x:
            x.read(); return x.status, f"{x.status} {int((time.time()-t0)*1000)}ms"
    except urllib.error.HTTPError as e:
        return e.code, f"{e.code} {int((time.time()-t0)*1000)}ms " + e.read().decode()[:160]
    except Exception as e:
        return 0, f"{type(e).__name__} {e}"

if __name__ == "__main__":
    print("POST /api/combos ->", json.dumps(post())[:200])
    code, msg = probe(NAME)
    print(f"probe {NAME} -> {code} | {msg}")
    sys.exit(0 if code == 200 else 1)

#!/usr/bin/env python3
"""Preflight model untuk cron agent job — arsitektur 2026-12-24 (pasca insiden hang 82940df0459c).

Aturan permanen:
- Cron agent job DILARANG pakai virtual auto-combo (auto/*). Complexity-aware
  routing di OmniRoute nge-escalasi auto combo ke minTier=premium; kalau model
  premium/agnes mati, nunggu non-streaming hang >1200s -> killed inactivity
  watchdog. Solusi: pin model KONKRET (routing langsung, tanpa complexity step).
- Tiap run agent job: jalankan `python3 cron_model_preflight.py --pick` duluan.
  Kalau output "PREFLIGHT FAIL all models dead" -> fail-fast: kirim 1 baris
  status ke TG lalu SELESAI (jangan lanjut kerja berat, jangan coba-coba model).
- Watcher no_agent (model-pin-healer) tiap 30 menit: --apply mengganti pin job
  ke model hidup pertama di chain -> self-heal kalau model pin mati.

Chain (urut prioritias: tercebut & paling sehat 24 jam terakhir dulu):
  1. moonshotai/kimi-k2.7-code  (cfp, sukses konsisten)
  2. deepseek/deepseek-v3.2     (probe tercebut)
  3. agnes/agnes-2.5-flash      (recovery backup, sempat stall >300s)

Mode:
  --pick  : coba chain, cetak "PREFLIGHT OK model=X" / "PREFLIGHT FAIL all models dead", exit 0/1
  --apply : --pick + tulis model hidup pertama ke jobs.json (atomic, silent kalau ga berubah)
  <model> : probe 1 model spesifik
"""
import json
import os
import re
import sys
import tempfile
import time
import urllib.request
import urllib.error

BASE = "http://localhost:20128/v1"
CHAIN = [
    "moonshotai/kimi-k2.7-code",
    "deepseek/deepseek-v3.2",
    "agnes/agnes-2.5-flash",
]
JOBS = "/root/.hermes/profiles/xendeep/cron/jobs.json"
CRON_AGENT_JOBS = ["82940df0459c"]  # job agent yang di-pin healer


def _key() -> str:
    import yaml

    c = yaml.safe_load(open("/root/.hermes/profiles/xendeep/config.yaml"))
    for p in c.get("custom_providers", []) or []:
        if "omni" in str(p.get("name", "")).lower():
            return str(p.get("api_key", "")).strip().strip('"').strip("'")
    return ""


def probe(model: str, timeout: int = 25) -> tuple[bool, str]:
    """1-token completion; True = hidup."""
    req = urllib.request.Request(
        f"{BASE}/chat/completions",
        data=json.dumps(
            {"model": model, "messages": [{"role": "user", "content": "ping"}],
             "max_tokens": 1, "stream": False}
        ).encode(),
        headers={"Content-Type": "application/json",
                 "Authorization": f"Bearer {_key()}"},
    )
    t0 = time.time()
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            r.read()
            return True, f"OK {model} {int((time.time()-t0)*1000)}ms status={r.status}"
    except urllib.error.HTTPError as e:
        return False, f"HTTP {e.code} ({model})"
    except Exception as e:
        return False, f"{type(e).__name__}: {e} ({model})"


def pick() -> tuple[str, list[str]]:
    """Kembali (model_hidup_atau_'', daftar pesan)."""
    msgs = []
    for m in CHAIN:
        ok, msg = probe(m)
        msgs.append(("OK" if ok else "FAIL") + " | " + msg)
        if ok:
            return m, msgs
    return "", msgs


def apply_pin() -> int:
    model, msgs = pick()
    # silent saat pin tak berubah / semua mati: no_agent hanya kirim stdout,
    # jadi pesan diagnostik ke stderr (stdout kosong = diam = tidak spam TG).
    for m in msgs:
        print(m, file=sys.stderr)
    if not model:
        print("PREFLIGHT-ALERT | all models dead — pin TIDAK diubah; cek egress/upstream OMR")
        return 1
    d = json.load(open(JOBS))
    jobs = d if isinstance(d, list) else d.get("jobs", d)
    is_list = isinstance(d, list)
    changed = []
    for j in jobs:
        if j.get("id") in CRON_AGENT_JOBS and j.get("model") != model:
            j["model"] = model
            changed.append(j.get("id"))
    if changed:
        fd, tmp = tempfile.mkstemp(dir=os.path.dirname(JOBS), prefix=".jobs.")
        with os.fdopen(fd, "w") as f:
            json.dump(d, f, indent=2)
        os.replace(tmp, JOBS)
        # stdout non-kosong = terkirim ke TG (perlu diketahui hanya saat ada swap)
        print(f"PREFERRED-SWAP | model pin -> {model} (jobs: {changed}); sebelumnya: auto-combo hang")
    return 0


if __name__ == "__main__":
    if len(sys.argv) > 1 and sys.argv[1] == "--combo":
        import omr_cron_combo as O
        code, msg = O.probe("cron-xendeep")
        ok = code == 200
        print(("PREFLIGHT OK | combo=cron-xendeep " if ok else "PREFLIGHT FAIL | combo=cron-xendeep ") + msg)
        if not ok:
            # self-heal OMR-native: refresh combo (upsert), coba lagi
            O.post(); code2, msg2 = O.probe("cron-xendeep")
            ok = code2 == 200
            print(("PREFLIGHT RECOVERED | " if ok else "PREFLIGHT FAIL after refresh | ") + msg2)
        sys.exit(0 if ok else 1)
    if len(sys.argv) > 1 and sys.argv[1] == "--pick":
        m, msgs = pick()
        print("\n".join(msgs))
        if m:
            print(f"PREFLIGHT OK model={m}")
            sys.exit(0)
        print("PREFLIGHT FAIL all models dead")
        sys.exit(1)
    if len(sys.argv) > 1 and sys.argv[1] == "--apply":
        sys.exit(apply_pin())
    # default: probe model default chain[0]
    ok, msg = probe(CHAIN[0])
    print(("PREFLIGHT OK | " if ok else "PREFLIGHT FAIL | ") + msg)
    sys.exit(0 if ok else 1)

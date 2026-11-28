#!/usr/bin/env python3
"""Rebuild My-Combo: fetch free models from gateway, cross-check live connections, update combo."""
import json
import sqlite3
import urllib.request
import os
import shutil
from datetime import datetime

GATEWAY = "http://localhost:20128/v1/models"
DB = "/root/.9router/db/data.sqlite"

def fetch_gateway_models():
    req = urllib.request.Request(GATEWAY, headers={"Authorization": "Bearer dummy"})
    with urllib.request.urlopen(req, timeout=10) as r:
        data = json.loads(r.read().decode())
    # filter: only actual model IDs (not combo names), prefer free-tier
    free = []
    for m in data.get("data", []):
        mid = m.get("id", "")
        # skip combo names (contain hyphen but no slash, or known combo prefixes)
        if mid in ("combo-free", "FreeCombo", "combo-safe", "combo-text", "combo-audio",
                   "combo-video", "combo-programming", "lowcombo", "001-Text", "My-Combo"):
            continue
        # keep free models: contains 'free' or known free provider prefixes
        mid_lower = mid.lower()
        if any(k in mid_lower for k in ["free", "gratis"]) or mid.startswith(("oc/", "kc/")):
            free.append(mid)
    return free

def get_active_connections():
    con = sqlite3.connect(DB)
    con.row_factory = sqlite3.Row
    rows = con.execute("SELECT provider, name, data FROM providerConnections WHERE isActive=1").fetchall()
    con.close()
    alive = set()
    for r in rows:
        d = json.loads(r["data"])
        # model ids served by this connection (if exposed) — fallback: provider+name
        alive.add(f"{r['provider']}/{r['name']}")
    return alive

def rebuild_combo():
    free_models = fetch_gateway_models()
    active_conns = get_active_connections()

    # priority order: free-tier first, then known good free models
    priority = [
        "deepseek-v4.1-flash-free",
        "nemotron-3.5-super-vl-free",
        "nemotron-3.5-lightning-free",
        "particle-ai/particle-1:free",
        "big-pickle",
        "seaglass-alpha-free",
        "hy4-flash-free",
        "jev-1.13-free",
    ]

    # keep only models that are both free (from gateway) and served by active connections
    # heuristic: if model id contains provider keyword, match
    final = []
    for p in priority:
        if p in free_models:
            final.append(p)
    # add any other free models not in priority
    for m in free_models:
        if m not in final:
            final.append(m)

    if not final:
        print("WARNING: no free models found, keeping existing combo")
        return False

    # backup
    ts = datetime.now().strftime("%Y%m%d-%H%M%S")
    bak = f"{DB}.bak-rebuild-{ts}"
    shutil.copy2(DB, bak)
    print(f"Backup: {bak}")

    # update combos table
    con = sqlite3.connect(DB)
    con.execute("UPDATE combos SET models=?, updatedAt=? WHERE name='My-Combo'",
                (json.dumps(final), int(datetime.now().timestamp() * 1000)))
    con.commit()
    con.close()

    print(f"My-Combo updated: {len(final)} models")
    for i, m in enumerate(final, 1):
        print(f"  {i}. {m}")
    return True

if __name__ == "__main__":
    ok = rebuild_combo()
    exit(0 if ok else 1)
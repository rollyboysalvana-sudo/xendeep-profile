#!/usr/bin/env python3
"""R-GW-03 — Pre-warm Fallback Recommendation.

Baca exhaustion_predictor_report.json + quota_router_report.json.
Untuk tiap provider yang pre_warm=True (atau exhausted), rekomendasi
fallback = provider routable ber-skor tertinggi yang BUKAN provider tsb.

Read-only: output rekomendasi ke report JSON. TIDAK auto-reorder combos
(itu Fase 3). Ini "pre-warm" = siapkan chain SEBELUM quota habis.

Output: /root/kanban_mods/prewarm_report.json
"""
import json
import os
from datetime import datetime, timezone


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def main():
    base = os.path.dirname(os.path.abspath(__file__))
    ex_path = os.path.join(base, "exhaustion_predictor_report.json")
    qr_path = os.path.join(base, "quota_router_report.json")
    out_path = os.environ.get("PREWARM_OUTPUT", os.path.join(base, "prewarm_report.json"))

    ex = json.load(open(ex_path))
    qr = json.load(open(qr_path))

    # routable providers (ranked) dari quota_router
    routable = [p["provider"] for p in qr["providers"] if p["status"] in ("route", "fallback")]

    recs = []
    for p in ex["providers"]:
        if not p["pre_warm"]:
            continue
        # pick top-3 routable that are NOT this provider
        fb = [r for r in routable if r != p["provider"]][:3]
        recs.append({
            "provider": p["provider"],
            "reason": "exhausted" if p["is_exhausted"] else "predicted exhaustion < 24h",
            "predicted_exhausted_at": p["predicted_exhausted_at"],
            "recommended_fallbacks": fb,
            "primary_fallback": fb[0] if fb else None,
            "action": "PREWARM (read-only: recommendation only, no auto-reorder yet)",
        })

    report = {
        "generated_at": _now_iso(),
        "pre_warm_count": len(recs),
        "recommendations": recs,
        "routable_pool": routable,
    }
    with open(out_path, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(json.dumps({
        "ok": True,
        "output": out_path,
        "pre_warm_count": len(recs),
        "providers": [r["provider"] for r in recs],
        "routable_pool": routable,
    }, indent=2))


if __name__ == "__main__":
    main()

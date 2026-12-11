#!/usr/bin/env python3
"""R-GW-02 — Exhaustion Predictor (moving-average usage rate).

Prediksi kapan provider akan exhausted, dari usage rate 24h + remaining
quota. Deterministic, read-only. Output: report JSON dengan
predicted_exhausted_at + pre-warm flag per provider.

Model sederhana (v1):
  usage_rate_per_h = tokens_used_24h / 24
  hours_to_exhaust = (limit - used) / usage_rate_per_h
  predicted_exhausted_at = now + hours_to_exhaust

Dua sumber data (gabungan, mana yang lebih fresh):
  1. provider_quota_state.tokens_used (di-fill R-GW-01, rolling 24h)
  2. quota_snapshots.remaining_percentage (sisa kuota, dari provider)

Pre-warm flag: predicted_exhausted_at < 24h → "pre_warm=true"
"""
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone, timedelta

DB_PATH = os.environ.get("OMNIRROUTE_DB", "/root/.omniroute/storage.sqlite")
OUTPUT = os.environ.get(
    "EXHAUSTION_PREDICTOR_OUTPUT",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "exhaustion_predictor_report.json"),
)
PRE_WARM_HOURS = 24


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _to_epoch_ms(ts):
    if ts is None:
        return None
    if isinstance(ts, (int, float)):
        return int(ts)
    try:
        return int(datetime.fromisoformat(str(ts).replace("Z", "+00:00")).timestamp() * 1000)
    except Exception:
        return None


def main():
    if not os.path.exists(DB_PATH):
        print(f"DB not found: {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    cur = con.cursor()
    now_ms = int(time.time() * 1000)
    now = datetime.now(timezone.utc)

    # distinct providers
    cur.execute("SELECT DISTINCT provider FROM provider_connections")
    providers = [r[0] for r in cur.fetchall() if r[0]]

    # token usage per provider (from provider_quota_state, filled by R-GW-01)
    cur.execute(
        "SELECT pc.provider, COALESCE(SUM(pqs.tokens_used),0) tokens "
        "FROM provider_quota_state pqs "
        "JOIN provider_connections pc ON pc.id = pqs.connection_id "
        "GROUP BY pc.provider"
    )
    usage = {}
    for r in cur.fetchall():
        usage[r["provider"]] = int(r["tokens"] or 0)

    # latest quota snapshot per provider (min remaining across windows)
    remaining_map, exhausted_map, reset_map = {}, {}, {}
    cur.execute(
        "SELECT provider, window_key, remaining_percentage, is_exhausted, next_reset_at, created_at "
        "FROM quota_snapshots ORDER BY created_at DESC"
    )
    for r in cur.fetchall():
        p = r["provider"]
        if p not in remaining_map:  # only first (latest per provider)
            remaining_map[p] = r["remaining_percentage"]
            exhausted_map[p] = bool(r["is_exhausted"])
            reset_map[p] = _to_epoch_ms(r["next_reset_at"])

    results = []
    for p in providers:
        used = usage.get(p, 0)
        remaining_pct = remaining_map.get(p)
        is_exhausted = exhausted_map.get(p, False)
        reset_at = reset_map.get(p)

        # usage rate: assume 24h window from provider_quota_state
        rate_per_hour = used / 24.0 if used > 0 else 0.0

        # predicted exhaustion
        if is_exhausted:
            hours_to_exhaust = 0.0
            predicted_at = now_ms
            pre_warm = True
            basis = "exhausted (hard)"
        elif remaining_pct is not None and remaining_pct > 0 and rate_per_hour > 0:
            # estimate limit from remaining% and usage
            # used/limit ≈ (1 - remaining%)  →  limit ≈ used / (1 - remaining%)
            est_limit = int(used / (1.0 - remaining_pct / 100.0)) if remaining_pct < 100 else 0
            hours_left = (est_limit - used) / rate_per_hour if rate_per_hour > 0 else None
            if hours_left is not None and hours_left > 0:
                predicted_at = now_ms + int(hours_left * 3600 * 1000)
                pre_warm = hours_left < PRE_WARM_HOURS
                basis = f"extrapolated (limit~{est_limit} tokens, rate {rate_per_hour:.0f}/h)"
            else:
                predicted_at = reset_at or None
                pre_warm = False
                basis = "no usable extrapolation; using reset_at"
        else:
            predicted_at = reset_at
            pre_warm = False
            basis = "no usage data; using reset_at"

        results.append({
            "provider": p,
            "tokens_used_24h": used,
            "usage_rate_per_hour": round(rate_per_hour, 1),
            "remaining_pct": remaining_pct,
            "is_exhausted": is_exhausted,
            "next_reset_at": reset_at,
            "predicted_exhausted_at": predicted_at,
            "pre_warm": pre_warm,
            "basis": basis,
        })

    con.close()

    results.sort(key=lambda x: (not x["pre_warm"], x.get("predicted_exhausted_at") or float("inf")))
    pre_warm_list = [r["provider"] for r in results if r["pre_warm"]]
    summary = {
        "total": len(results),
        "exhausted": sum(1 for r in results if r["is_exhausted"]),
        "pre_warm_required": pre_warm_list,
        "now": _now_iso(),
    }
    report = {"generated_at": _now_iso(), "providers": results, "summary": summary}
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(json.dumps({"ok": True, "output": OUTPUT, **summary}, indent=2))


if __name__ == "__main__":
    main()

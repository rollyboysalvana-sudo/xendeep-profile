#!/usr/bin/env python3
"""Provider Health Scoring — baca DB OmniRoute, hitung health per provider.

Output: /root/kanban_mods/provider_health_report.json
Cron: no_agent, deliver local, 0 */6 * * *

Schema health:
  {
    "generated_at": "ISO",
    "providers": {
      "provider_name": {
        "name": str,
        "is_active": bool,
        "health_score": float 0-100,
        "last_success_ms": int,
        "error_rate_24h": float,
        "total_calls_24h": int,
        "quota_remaining": str|null,
        "backoff_level": int,
        "status": "healthy|degraded|error|unknown"
      }
    },
    "summary": {"total": int, "healthy": int, "degraded": int, "error": int}
  }
"""
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone, timedelta

DB_PATH = os.environ.get("OMNIRROUTE_DB", "/root/.omniroute/storage.sqlite")
OUTPUT = os.environ.get(
    "PROVIDER_HEALTH_OUTPUT",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "provider_health_report.json"),
)


def _now_iso() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _calc_health(conn, provider: str, conn_row: dict) -> dict:
    """Hitung health score untuk satu provider."""
    # Last success from call_logs (24h window)
    ts_24h = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S")
    cur = conn.cursor()

    # Total calls 24h
    cur.execute(
        "SELECT COUNT(*), "
        "SUM(CASE WHEN status < 400 THEN 1 ELSE 0 END) "
        "FROM call_logs "
        "WHERE provider = ? AND timestamp >= ?",
        (provider, ts_24h),
    )
    total_24h, success_24h = cur.fetchone() or (0, 0)
    total_24h = int(total_24h or 0)
    success_24h = int(success_24h or 0)
    error_rate = 1.0 - (success_24h / total_24h) if total_24h > 0 else 0.0

    # Last success latency
    cur.execute(
        "SELECT duration FROM call_logs "
        "WHERE provider = ? AND status < 400 "
        "ORDER BY timestamp DESC LIMIT 1",
        (provider,),
    )
    row = cur.fetchone()
    last_success_ms = int(row[0]) if row and row[0] else 0

    # Quota from provider_quota_state (jika ada)
    quota_remaining = None
    try:
        cur.execute(
            "SELECT quota_remaining, quota_limit FROM provider_quota_state WHERE provider = ? LIMIT 1",
            (provider,),
        )
        qrow = cur.fetchone()
        if qrow and qrow[0] is not None:
            quota_remaining = f"{qrow[0]}/{qrow[1]}" if qrow[1] else str(qrow[0])
    except Exception:
        pass

    # Health score:
    #  start 100, minus error_rate*50, minus backoff*10, minus jika last_success > 10s
    backoff = conn_row.get("backoff_level", 0) or 0
    score = 100.0
    score -= min(error_rate * 50, 50)
    score -= min(backoff * 10, 30)
    if last_success_ms > 10000:
        score -= 10
    score = max(0.0, min(100.0, round(score, 1)))

    # Status
    if score >= 80 and backoff < 3:
        status = "healthy"
    elif score >= 50:
        status = "degraded"
    elif total_24h > 0 and error_rate > 0.5:
        status = "error"
    else:
        status = "unknown"

    return {
        "name": provider,
        "is_active": bool(conn_row.get("is_active", 1)),
        "health_score": score,
        "last_success_ms": last_success_ms,
        "error_rate_24h": round(error_rate, 4),
        "total_calls_24h": total_24h,
        "quota_remaining": quota_remaining,
        "backoff_level": backoff,
        "status": status,
    }


def main():
    if not os.path.exists(DB_PATH):
        print(f"DB not found: {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    conn = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # Read all active providers
    cur.execute(
        "SELECT provider, name, is_active, backoff_level, last_error, last_error_at, last_tested "
        "FROM provider_connections WHERE is_active = 1"
    )
    rows = [dict(r) for r in cur.fetchall()]

    providers = {}
    for row in rows:
        provider_key = row["provider"] or row["name"]
        if provider_key:
            providers[provider_key] = _calc_health(conn, provider_key, row)

    conn.close()

    # Summary
    statuses = [p["status"] for p in providers.values()]
    summary = {
        "total": len(providers),
        "healthy": statuses.count("healthy"),
        "degraded": statuses.count("degraded"),
        "error": statuses.count("error"),
        "unknown": statuses.count("unknown"),
    }

    report = {
        "generated_at": _now_iso(),
        "providers": providers,
        "summary": summary,
    }

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(json.dumps({
        "ok": True,
        "output": OUTPUT,
        "providers_scanned": summary["total"],
        "healthy": summary["healthy"],
        "degraded": summary["degraded"],
        "error": summary["error"],
        "unknown": summary["unknown"],
    }, indent=2))


if __name__ == "__main__":
    main()

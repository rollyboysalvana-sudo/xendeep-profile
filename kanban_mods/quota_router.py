"""Quota-Aware Model Router — decision layer (deterministic, read-only).

Ide #3 (optimizer backlog). NOT a live router: it computes a composite
"route score" per provider and emits a ranked routing recommendation that
can be surfaced on the kanban board / fed to 9router config. It only READS
the OmniRoute DB (mode=ro). No production write.

Score model (0-100, higher = prefer):
  base = 100
  - quota: (1 - remaining_pct) * 40          # exhausted quota dominates
  - errors: error_rate_24h * 30             # from call_logs
  - backoff: min(backoff_level * 10, 30)    # from provider_connections
  - latency: penalty if avg_ms > 15s        # from call_logs
  if is_exhausted (hard quota) -> score forced low + flag 'exhausted'

Data sources (all read-only):
  /root/.omniroute/storage.sqlite
    - quota_snapshots        (remaining_percentage, is_exhausted, next_reset_at)
    - provider_connections   (backoff_level, is_active, last_error_at)
    - call_logs             (status, duration) -> error_rate_24h, avg_ms

Output: /root/kanban_mods/quota_router_report.json
"""
import json
import os
import sqlite3
import sys
from datetime import datetime, timezone, timedelta

DB_PATH = os.environ.get("OMNIRROUTE_DB", "/root/.omniroute/storage.sqlite")
OUTPUT = os.environ.get(
    "QUOTA_ROUTER_OUTPUT",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "quota_router_report.json"),
)


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _latest_quota(cur, provider):
    """Most recent quota snapshot per provider (across window_keys).

    Returns (remaining_pct or None, any_exhausted bool, worst_reset_at).
    remaining = min across windows (the binding constraint).
    """
    cur.execute(
        "SELECT window_key, remaining_percentage, is_exhausted, next_reset_at, created_at "
        "FROM quota_snapshots WHERE provider = ? ORDER BY created_at DESC",
        (provider,),
    )
    rows = cur.fetchall()
    if not rows:
        return None, False, None
    remaining = min((r["remaining_percentage"] or 100.0) for r in rows)
    exhausted = any(r["is_exhausted"] for r in rows)
    resets = [r["next_reset_at"] for r in rows if r["next_reset_at"]]
    worst_reset = min(resets) if resets else None
    return remaining, exhausted, worst_reset


def _call_log_stats(cur, provider):
    ts = (datetime.now(timezone.utc) - timedelta(hours=24)).strftime("%Y-%m-%dT%H:%M:%S")
    cur.execute(
        "SELECT COUNT(*) n, "
        "SUM(CASE WHEN status>=400 THEN 1 ELSE 0 END) e, "
        "AVG(duration) ms FROM call_logs WHERE provider=? AND timestamp>=?",
        (provider, ts),
    )
    n, e, ms = cur.fetchone()
    n = int(n or 0)
    e = int(e or 0)
    er = (e / n) if n else 0.0
    return er, n, int(ms or 0)


def _score(remaining_pct, exhausted, error_rate, backoff, avg_ms):
    base = 100.0
    quota_pen = 0.0
    if remaining_pct is not None:
        quota_pen = (1.0 - remaining_pct / 100.0) * 40.0
    if exhausted:
        quota_pen = max(quota_pen, 40.0)  # hard-exhausted = full quota penalty
    err_pen = min(error_rate * 30.0, 30.0)
    back_pen = min(backoff * 10.0, 30.0)
    lat_pen = 10.0 if avg_ms > 15000 else 0.0
    score = base - quota_pen - err_pen - back_pen - lat_pen
    score = max(0.0, min(100.0, round(score, 1)))
    # classify
    if exhausted:
        status = "exhausted"
    elif score >= 80:
        status = "route"
    elif score >= 50:
        status = "fallback"
    else:
        status = "avoid"
    return score, status


def main():
    if not os.path.exists(DB_PATH):
        print(f"DB not found: {DB_PATH}", file=sys.stderr)
        sys.exit(1)
    con = sqlite3.connect(f"file:{DB_PATH}?mode=ro", uri=True)
    con.row_factory = sqlite3.Row
    cur = con.cursor()

    cur.execute("SELECT DISTINCT provider FROM provider_connections")
    providers = [r[0] for r in cur.fetchall() if r[0]]

    # active connections + backoff per provider
    active_map, backoff_map = {}, {}
    cur.execute(
        "SELECT provider, MAX(is_active) act, MAX(backoff_level) bo FROM provider_connections GROUP BY provider"
    )
    for r in cur.fetchall():
        active_map[r[0]] = bool(r["act"])
        backoff_map[r[0]] = int(r["bo"] or 0)

    results = []
    for p in providers:
        remaining, exhausted, worst_reset = _latest_quota(cur, p)
        er, n, avg_ms = _call_log_stats(cur, p)
        score, status = _score(remaining, exhausted, er, backoff_map.get(p, 0), avg_ms)
        results.append({
            "provider": p,
            "active": active_map.get(p, False),
            "route_score": score,
            "status": status,
            "quota_remaining_pct": remaining,
            "quota_exhausted": exhausted,
            "quota_reset_at": worst_reset,
            "error_rate_24h": round(er, 4),
            "calls_24h": n,
            "backoff_level": backoff_map.get(p, 0),
            "avg_latency_ms": avg_ms,
        })
    con.close()

    results.sort(key=lambda x: -x["route_score"])
    for i, r in enumerate(results):
        r["rank"] = i + 1
        # active providers only are routable; mark inactive
        if not r["active"]:
            r["status"] = "inactive"

    routable = [r for r in results if r["active"] and r["status"] in ("route", "fallback")]
    summary = {
        "total_providers": len(results),
        "routable": len(routable),
        "exhausted": sum(1 for r in results if r["quota_exhausted"]),
        "avoid": sum(1 for r in results if r["status"] == "avoid"),
        "inactive": sum(1 for r in results if r["status"] == "inactive"),
        "primary_recommendation": routable[0]["provider"] if routable else None,
    }

    report = {"generated_at": _now_iso(), "providers": results, "summary": summary}
    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(json.dumps({"ok": True, "output": OUTPUT, **summary}, indent=2))


if __name__ == "__main__":
    main()

#!/usr/bin/env python3
"""R-GW-01 — provider_quota_state fill pipeline.

Kasus E (wiki): tabel provider_quota_state kosong padahal dimaksudkan utk
track token usage per (connection_id, model). Script ini:

1. BACKFILL — baca call_logs 24h terakhir, aggregate tokens_in+tokens_out
   per (connection_id, model, provider), tulis ke provider_quota_state.
   Idempotent: UPSERT (INSERT ... ON CONFLICT UPDATE).
2. ONGOING — tiap run update window_start/window_reset.

Read-only terhadap call_logs; write hanya ke provider_quota_state
(sesuai Fase 2 design decision di wiki: fill the gap, bukan auto-write combos).

Output: /root/kanban_mods/provider_quota_state_report.json
"""
import json
import os
import sqlite3
import sys
import time
from datetime import datetime, timezone, timedelta

DB_PATH = os.environ.get("OMNIRROUTE_DB", "/root/.omniroute/storage.sqlite")
OUTPUT = os.environ.get(
    "PROVIDER_QUOTA_STATE_OUTPUT",
    os.path.join(os.path.dirname(os.path.abspath(__file__)), "provider_quota_state_report.json"),
)
HOURS = 24


def _now_iso():
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def _ts_ago_iso(hours: int) -> str:
    return (datetime.now(timezone.utc) - timedelta(hours=hours)).strftime("%Y-%m-%dT%H:%M:%S")


def main():
    if not os.path.exists(DB_PATH):
        print(f"DB not found: {DB_PATH}", file=sys.stderr)
        sys.exit(1)

    # DB: read call_logs ro, write provider_quota_state rw
    con_rw = sqlite3.connect(DB_PATH)
    con_rw.row_factory = sqlite3.Row
    cur = con_rw.cursor()

    ts_ago = _ts_ago_iso(HOURS)
    now_ms = int(time.time() * 1000)

    # 1) aggregate last 24h call_logs by (connection_id, model)
    cur.execute(
        """
        SELECT
            cl.connection_id,
            cl.model,
            cl.provider,
            COUNT(*) AS calls,
            SUM(CASE WHEN cl.status < 400 THEN 1 ELSE 0 END) AS ok,
            SUM(CASE WHEN cl.status >= 400 THEN 1 ELSE 0 END) AS err,
            COALESCE(SUM(cl.tokens_in), 0) AS tok_in,
            COALESCE(SUM(cl.tokens_out), 0) AS tok_out
        FROM call_logs cl
        WHERE cl.timestamp >= ?
          AND cl.connection_id IS NOT NULL
          AND cl.connection_id != ''
        GROUP BY cl.connection_id, cl.model
        HAVING calls > 0
        """,
        (ts_ago,),
    )
    rows = cur.fetchall()

    upserted = 0
    detail = []
    for r in rows:
        connection_id = r["connection_id"]
        model = r["model"] or "unknown"
        provider = r["provider"]
        total_tokens = int(r["tok_in"] or 0) + int(r["tok_out"] or 0)
        calls = int(r["calls"] or 0)
        ok = int(r["ok"] or 0)
        err = int(r["err"] or 0)

        # token_limit: pakai 0 (unknown) — nanti diisi dari provider_quota_state
        # atau provider_plans jika tersedia
        # window_start = 24h ago, window_reset = now (rolling)
        cur.execute(
            """
            INSERT INTO provider_quota_state(
                connection_id, model, tokens_used, token_limit,
                window_start, window_reset, updated_at
            ) VALUES (?,?,?,?,?,?,?)
            ON CONFLICT(connection_id, model) DO UPDATE SET
                tokens_used = excluded.tokens_used,
                window_start = excluded.window_start,
                window_reset = excluded.window_reset,
                updated_at = excluded.updated_at
            """,
            (
                connection_id,
                model,
                total_tokens,
                0,
                now_ms - HOURS * 3600 * 1000,
                now_ms,
                _now_iso(),
            ),
        )
        upserted += 1
        detail.append({
            "provider": provider,
            "model": model,
            "connection_id": connection_id[:12] + "...",
            "calls_24h": calls,
            "ok": ok,
            "err": err,
            "error_rate": round(err / calls, 4) if calls else 0.0,
            "tokens_total_24h": total_tokens,
        })

    con_rw.commit()

    # 2) verify: row count after
    cur.execute("SELECT COUNT(*) FROM provider_quota_state")
    row_count = cur.fetchone()[0]

    # sort detail by tokens desc
    detail.sort(key=lambda x: -x["tokens_total_24h"])

    report = {
        "generated_at": _now_iso(),
        "window_hours": HOURS,
        "upserted": upserted,
        "provider_quota_state_rows": row_count,
        "entries": detail,
        "notes": "Backfill from call_logs last 24h. tokens_used = sum(tokens_in+tokens_out) per (connection_id, model) over window. Idempotent UPSERT.",
    }
    con_rw.close()

    with open(OUTPUT, "w", encoding="utf-8") as f:
        json.dump(report, f, indent=2, ensure_ascii=False)

    print(json.dumps({
        "ok": True,
        "output": OUTPUT,
        "upserted": upserted,
        "rows_now": row_count,
        "top_by_tokens": [e["model"] for e in detail[:5]],
    }, indent=2))


if __name__ == "__main__":
    main()

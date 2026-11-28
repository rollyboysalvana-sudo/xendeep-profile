#!/usr/bin/env python3
"""Pantau pemakaian token 9router dari usageHistory (read-only).

  python3 /root/pantau_token.py            # ringkasan hari ini
  python3 /root/pantau_token.py 7          # 7 hari terakhir
  python3 /root/pantau_token.py 1 --model  # distribusi per model (cek round-robin)
"""
import sqlite3, sys, datetime as dt
from collections import Counter

DB = "file:/root/.9router/db/data.sqlite?mode=ro"
days = int(sys.argv[1]) if len(sys.argv) > 1 and sys.argv[1].isdigit() else 1
by_model = "--model" in sys.argv

c = sqlite3.connect(DB, uri=True)
since = (dt.datetime.now(dt.UTC) - dt.timedelta(days=days)).strftime("%Y-%m-%dT%H:%M:%S")

rows = c.execute(
    "SELECT timestamp, provider, model, apiKey, promptTokens, completionTokens, cost, status "
    "FROM usageHistory WHERE timestamp >= ? ORDER BY timestamp", (since,)
).fetchall()

if not rows:
    print(f"Tidak ada request dalam {days} hari terakhir.")
    raise SystemExit

tp = sum(r[4] or 0 for r in rows)
tc = sum(r[5] or 0 for r in rows)
cost = sum(r[6] or 0 for r in rows)
ok = sum(1 for r in rows if (r[7] or "").lower() in ("ok", "success", "200"))

print(f"Periode      : {days} hari ({len(rows)} request)")
print(f"Sukses       : {ok} ({ok*100//len(rows)}%)")
print(f"Prompt token : {tp:,}")
print(f"Output token : {tc:,}")
print(f"Total token  : {tp+tc:,}")
print(f"Biaya        : ${cost:.4f}")

if by_model:
    print("\nDistribusi per model (round-robin check):")
    cnt = Counter(r[2] or "?" for r in rows)
    for m, n in cnt.most_common():
        print(f"  {n:5d}  {m}")
    print(f"\nModel unik: {len(cnt)}")
    spread = max(cnt.values()) / (len(rows) / len(cnt))
    print(f"Rasio sebaran: {spread:.2f}x rata-rata " + ("(merata)" if spread < 1.5 else "(tidak merata)"))

print("\nPer provider:")
for p, n in Counter(r[1] or "?" for r in rows).most_common():
    print(f"  {n:5d}  {p}")

print("\nError terakhir:")
errs = [r for r in rows if (r[7] or "").lower() not in ("ok", "success", "200")][-5:]
for r in errs:
    print(f"  {r[0][:19]}  {r[2]}  {r[7]}")
if not errs:
    print("  (tidak ada)")

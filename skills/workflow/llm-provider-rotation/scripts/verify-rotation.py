#!/usr/bin/env /root/.venv-pdf/bin/python
"""Verify 9router round-robin rotation is active."""
import sqlite3, json

c = sqlite3.connect('/root/.9router/db/data.sqlite')

# 1. Combo model count
combo = c.execute("SELECT models FROM combos WHERE name='My-Combo'").fetchone()
models = json.loads(combo[0])
print(f"✓ My-Combo has {len(models)} models")

# 2. Active providers
provs = c.execute("SELECT provider FROM providerConnections WHERE isActive=1").fetchall()
active = [r[0] for r in provs]
print(f"✓ {len(active)} active providers: {', '.join(active[:5])}{'...' if len(active)>5 else ''}")

# 3. Today distribution
today = c.execute("SELECT json_extract(data, '$.byProvider') FROM usageDaily ORDER BY dateKey DESC LIMIT 1").fetchone()
if today:
    d = json.loads(today[0])
    print("✓ Today's distribution:")
    for p, v in d.items():
        if v['requests'] > 0:
            print(f"  - {p}: {v['requests']} requests")

# 4. Last 10 request providers
last10 = c.execute("SELECT provider FROM usageHistory ORDER BY id DESC LIMIT 10").fetchall()
providers_last10 = [r[0] for r in last10]
unique = len(set(providers_last10))
print(f"✓ Last 10 requests: {', '.join(providers_last10)}")
print(f"✓ Unique providers in last 10: {unique}/10 → {'ROTATING OK ✓' if unique > 3 else 'STUCK ✗'}")

# 5. Status summary
status_counts = c.execute("SELECT status, count(*) FROM usageHistory WHERE timestamp>=date('now') GROUP BY status").fetchall()
print("✓ Status today:", dict(status_counts))

print("\n--- Rotation status: OK ---" if unique > 3 else "\n--- Rotation status: NEEDS ATTENTION ---")
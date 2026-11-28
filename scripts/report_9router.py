import sqlite3, json
from collections import defaultdict

con = sqlite3.connect('/root/.9router/db/data.sqlite')
con.row_factory = sqlite3.Row

print("== USAGE ==")
for r in con.execute("SELECT dateKey, data FROM usageDaily ORDER BY dateKey DESC LIMIT 4"):
    j = json.loads(r['data'])
    print(f"{r['dateKey']}: req={j.get('requests')} cost=${j.get('cost'):.2f} providers={list(j.get('byProvider', {}))}")

j = json.loads(con.execute("SELECT data FROM usageDaily WHERE dateKey='2026-11-28'").fetchone()['data'])
print("\nTODAY by provider:")
for p, v in j.get('byProvider', {}).items():
    print(f"  {p}: req={v['requests']} prompt={v['promptTokens']} cached={v.get('cachedTokens',0)} cost=${v['cost']:.4f}")
print("TODAY by model:")
for m, v in j.get('byModel', {}).items():
    print(f"  {m}: req={v['requests']}")

print("\n== COMBOS ==")
for r in con.execute("SELECT name, models FROM combos ORDER BY name"):
    models = json.loads(r['models'])
    print(f"{r['name']} ({len(models)}): {models[:6]}{'...' if len(models)>6 else ''}")

print("\n== FREE vs PAID mix per combo (rough) ==")
for r in con.execute("SELECT name, models FROM combos ORDER BY name"):
    models = json.loads(r['models'])
    free = sum(1 for m in models if 'free' in m.lower())
    print(f"  {r['name']}: {free}/{len(models)} free-tagged")

print("\n== CONNECTION FRESHNESS ==")
now = '2026-11-28'
for r in con.execute("SELECT provider, name, data FROM providerConnections ORDER BY provider"):
    d = json.loads(r['data'])
    err = d.get('errorCode')
    lu = d.get('lastUsedAt') or 'never'
    print(f"  {r['provider']:<20} {r['name']:<28} err={str(err):<5} backoff={str(d.get('backoffLevel')):<3} last={lu[:16]}")

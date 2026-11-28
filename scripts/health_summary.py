import sqlite3, json, datetime, os

con = sqlite3.connect('/root/.9router/db/data.sqlite')
con.row_factory = sqlite3.Row

# Get all connection rows and parse error codes
rows = con.execute("SELECT id, provider, name, data FROM providerConnections").fetchall()

summary = []
for r in rows:
    d = json.loads(r['data'])
    error = d.get('lastError', '')
    code = d.get('errorCode')
    # extract HTTP-ish code from error text if missing
    if code is None:
        import re
        m = re.search(r'\[(\d{3})\]', str(error))
        if m: code = int(m.group(1))
    summary.append({
        'provider': r['provider'],
        'name': r['name'],
        'errorCode': code,
        'backoffLevel': d.get('backoffLevel'),
        'lastUsedAt': d.get('lastUsedAt'),
        'expiresAt': d.get('expiresAt'),
        'lastError': str(error)[:200],
    })

# Group by provider
from collections import defaultdict
by_prov = defaultdict(list)
for s in summary:
    by_prov[s['provider']].append(s)

print("== PROVIDER HEALTH SUMMARY ==")
for prov, items in sorted(by_prov.items()):
    errs = defaultdict(int)
    for i in items:
        errs[i['errorCode']] += 1
    print(f"\n{prov} ({len(items)} accounts): errorCodes={dict(errs)}")
    for i in items:
        print(f"  - {i['name']}: code={i['errorCode']} backoff={i['backoffLevel']} lastUsed={i['lastUsedAt']}")

# Today's usage
print("\n== TODAY USAGE (2026-11-28) ==")
row = con.execute("SELECT data FROM usageDaily WHERE date='2026-11-28'").fetchone()
if row:
    j = json.loads(row['data'])
    print("requests:", j.get('requests'))
    print("promptTokens:", j.get('promptTokens'))
    print("completionTokens:", j.get('completionTokens'))
    print("cost:", j.get('cost'))
    print("byProvider:", json.dumps(j.get('byProvider'), indent=2)[:1000])
    print("byModel (top):", list(j.get('byModel', {}).keys())[:15])
else:
    print("no row")

# Combos
print("\n== COMBOS ==")
for r in con.execute("SELECT name, model_ids FROM combos"):
    models = json.loads(r['model_ids'])
    print(f"{r['name']}: {len(models)} models")
    print("   ", models[:8], "..." if len(models)>8 else "")

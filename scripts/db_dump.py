import sqlite3, json

con = sqlite3.connect('/root/.9router/db/data.sqlite')
con.row_factory = sqlite3.Row

print("== SETTINGS ==")
for r in con.execute("SELECT * FROM settings"):
    print(dict(r))

print("\n== PROVIDER CONNECTIONS (names + active) ==")
for r in con.execute("SELECT * FROM providerConnections"):
    d = dict(r)
    print({k: v for k, v in d.items() if 'key' not in k.lower() and 'token' not in k.lower() and 'auth' not in k.lower() and 'secret' not in k.lower()})

print("\n== API KEYS (masked names) ==")
for r in con.execute("SELECT * FROM apiKeys"):
    d = dict(r)
    if isinstance(d.get('key'), str) and len(d['key']) > 8:
        d['key'] = d['key'][:6] + '...' + d['key'][-4:]
    print(d)

print("\n== PROXY POOLS ==")
try:
    for r in con.execute("SELECT * FROM proxyPools"):
        print(dict(r))
except Exception as e:
    print("err", e)

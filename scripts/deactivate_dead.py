import sqlite3, json

db = '/root/.9router/db/data.sqlite'
con = sqlite3.connect(db)

cur = con.execute("SELECT id, provider, name, data FROM providerConnections")
dead = []
for row in cur.fetchall():
    cid, provider, name, data = row
    d = json.loads(data)
    err = d.get('errorCode')
    if err:  # has an error -> mark inactive
        d['isActive'] = False
        con.execute("UPDATE providerConnections SET isActive=0 WHERE id=?", (cid,))
        dead.append(f"{provider}/{name} (err={err})")

con.commit()
con.close()
print(f"Marked {len(dead)} accounts inactive:")
for d in dead:
    print("  -", d)

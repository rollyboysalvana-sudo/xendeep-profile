import sqlite3, json, shutil, time

db = '/root/.9router/db/data.sqlite'
shutil.copy(db, f"{db}.bak-{int(time.time())}")

con = sqlite3.connect(db)
con.row_factory = sqlite3.Row

# Build list of active models: only opencode + kilocode + openrouter free
active_models = [
    "oc/deepseek-v4.1-flash-free",
    "oc/nemotron-3.5-super-vl-free",
    "oc/nemotron-3.5-lightning-free",
    "oc/mimo-v2.6-flash-free",
    "oc/iceman-free",
    "oc/flint-40b-free",
    "oc/beam-free",
    "openrouter/particle-ai/particle-1:free",
    "openrouter/baidu/ernie-5.5-flash-preview:free",
    "openrouter/liquid/lfm-3-1.7b:free"
]

con.execute("UPDATE combos SET models=? WHERE name='My-Combo'", (json.dumps(active_models),))

# Update settings: combo strategy -> fallback for My-Combo
row = con.execute("SELECT data FROM settings WHERE id=1").fetchone()
data = json.loads(row['data'])
data.setdefault('comboStrategies', {})['My-Combo'] = {
    "strategy": "fallback",
    "stickyRoundRobinLimit": 1,
    "autoSwitch": True
}
con.execute("UPDATE settings SET data=? WHERE id=1", (json.dumps(data),))
con.commit()
print("My-Combo cleaned -> 10 active free models, strategy=fallback.")

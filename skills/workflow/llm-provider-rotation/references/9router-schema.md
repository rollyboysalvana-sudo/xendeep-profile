# 9router SQLite Schema — Tabel Kunci & Query Berguna

Database: `/root/.9router/db/data.sqlite`

---

## Tabel `settings` (id=1)

Kolom: `id`, `data` (JSON)

Field penting di `data`:
- `fallbackStrategy`: `"round-robin"` | `"priority"` | ...
- `comboStrategy`: `"round-robin"` | ...
- `providerStrategies`: per-provider override
- `capacityAdapter`: vision/audioInput roundRobin flags
- `tunnelUrl`: Cloudflare tunnel untuk UI
- `ponytailEnabled`, `headroomEnabled`, `cavemanEnabled`: feature flags

```sql
SELECT json_extract(data, '$.fallbackStrategy') AS fallback,
       json_extract(data, '$.comboStrategy') AS combo,
       json_extract(data, '$.providerStrategies') AS providerStrat
FROM settings WHERE id=1;
```

---

## Tabel `combos`

Kolom: `id`, `name`, `kind`, `models` (JSON array string), `createdAt`, `updatedAt`

```sql
-- Lihat combo aktif
SELECT name, models FROM combos WHERE name='My-Combo';

-- Jumlah model
SELECT json_array_length(models) FROM combos WHERE name='My-Combo';

-- Tambah model ke combo (SQLite JSON1)
UPDATE combos SET models = json_insert(models, '$[#]', '"provider/model"') WHERE name='My-Combo';
```

---

## Tabel `providerConnections`

Kolom: `id`, `provider`, `authType`, `name`, `email`, `priority`, `isActive`, `data` (JSON), `createdAt`, `updatedAt`

Field `data` berisi `apiKey` / `accessToken` / `refreshToken` / `testStatus`.

```sql
-- Provider aktif
SELECT provider, name, priority, json_extract(data, '$.testStatus') AS status
FROM providerConnections WHERE isActive=1 ORDER BY priority;
```

---

## Tabel `apiKeys`

Kolom: `id` (UUID), `key` (token `sk-...` untuk endpoint `/v1`), `name` (label, mis. "Default Key", "My-Combo", "zork"), `machineId` (8-char hex; pembeda akun), `isActive` (0/1), `accessRestricted` (0/1), `accessAllow` (JSON array), `createdAt`.

**Ini sumber key yang valid untuk panggil endpoint `http://127.0.0.1:20128/v1`** — BUKAN `/root/.9router/auth/cli-secret` (key CLI, ditolak 401).

```sql
-- Lihat semua key + nama + machineId (untuk deteksi key asing / multi-akun)
SELECT name, substr(key,1,12) AS key_prefix, machineId, isActive, createdAt
FROM apiKeys ORDER BY createdAt;

-- Per-baris (redact secret sebelum tampil ke user)
SELECT name, machineId,
       CASE WHEN isActive=1 THEN 'aktif' ELSE 'nonaktif' END AS status
FROM apiKeys;
```

**Cara baca aman (redact key):** pakai `/root/.venv-pdf/bin/python` dan potong kolom `key` ke prefix saja (mis. `str(key)[:8]+'...'`) sebelum menampilkan ke chat — `terminal` stdout me-redact otomatis tapi jangan diandalkan.

**Untuk audit "siapa pakai key":**
```sql
-- Semua request dikelompokkan per key → kalau cuma satu key, tidak ada key asing
SELECT apiKey, count(*) AS req FROM usageHistory GROUP BY apiKey;

-- Distribusi per-jam (cari lonjakan di jam tak wajar, mis. dini hari = cron/gateway sendiri)
SELECT substr(timestamp,1,13) AS jam, count(*) AS req
FROM usageHistory GROUP BY jam ORDER BY req DESC LIMIT 20;
```

**Key dari DB vs config:** key yang dipakai Hermes ke 9router ada juga di `/root/.hermes/config.yaml` → `custom_providers[*].api_key`. Dua-duanya harus konsisten; `cli-secret` JANGAN dipakai sebagai auth `/v1`.

---

## Tabel `usageDaily`

Kolom: `dateKey` (YYYY-MM-DD), `data` (JSON)

`data` structure:
```json
{
  "requests": 848,
  "promptTokens": 130225756,
  "completionTokens": 471040,
  "cost": 1.03,
  "byProvider": {
    "codebuddy-intl": {"requests": 791, "promptTokens": ..., "cost": 0.78},
    "openrouter": {"requests": 16, "cost": 0},
    "gemini": {"requests": 24, "cost": 0.26}
  }
}
```

```sql
-- Hari ini
SELECT dateKey, json_extract(data, '$.requests') AS req,
       json_extract(data, '$.byProvider') AS byProv
FROM usageDaily ORDER BY dateKey DESC LIMIT 1;
```

---

## Tabel `usageHistory`

Kolom: `id`, `timestamp`, `provider`, `model`, `connectionId`, `apiKey`, `endpoint`, `promptTokens`, `completionTokens`, `cost`, `status`, `tokens` (JSON), `meta`

`status`: `"ok"` | `"error"` | `"timeout"` | ...

```sql
-- 15 request terakhir
SELECT timestamp, provider, model, status FROM usageHistory ORDER BY id DESC LIMIT 15;

-- Status summary hari ini
SELECT status, count(*) FROM usageHistory WHERE timestamp>=date('now') GROUP BY status;

-- Error detail
SELECT timestamp, provider, model, json_extract(tokens, '$.error') AS err
FROM usageHistory WHERE status!='ok' AND timestamp>=date('now') ORDER BY id DESC LIMIT 10;
```

---

## Tabel `requestDetails`

Kolom: `id`, `timestamp`, `provider`, `model`, `connectionId`, `status`, `data` (JSON)

`data` berisi detail request/response headers, latency, dll.

```sql
SELECT timestamp, provider, model, status, json_extract(data, '$.latencyMs') AS latency
FROM requestDetails ORDER BY id DESC LIMIT 20;
```

---

## Query Gabungan: Health Check Rotasi

```bash
/root/.venv-pdf/bin/python << 'PY'
import sqlite3, json
c = sqlite3.connect('/root/.9router/db/data.sqlite')

# 1. Combo check
combo = c.execute("SELECT models FROM combos WHERE name='My-Combo'").fetchone()
print(f"My-Combo models: {json.loads(combo[0])[:5]}... (total {len(json.loads(combo[0]))})")

# 2. Provider active
provs = c.execute("SELECT provider, json_extract(data, '$.testStatus') FROM providerConnections WHERE isActive=1").fetchall()
print("Active providers:", provs)

# 3. Today distribution
today = c.execute("SELECT json_extract(data, '$.byProvider') FROM usageDaily ORDER BY dateKey DESC LIMIT 1").fetchone()
if today:
    print("Today distribution:", json.loads(today[0]))

# 4. Last 10 requests providers
last10 = c.execute("SELECT provider FROM usageHistory ORDER BY id DESC LIMIT 10").fetchall()
print("Last 10 providers:", [r[0] for r in last10])

# 5. Rotation check: are last 10 using different providers?
providers_last10 = [r[0] for r in last10]
unique = len(set(providers_last10))
print(f"Unique providers in last 10: {unique}/10 → {'ROTATING' if unique > 3 else 'STUCK'}")
PY
```

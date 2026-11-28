# Wiki Lokal: Penjaga Token & 9router Setup

## Ringkasan Sistem

Sistem **penjaga-token v2.1** (watchdog model Hermes) + **9router** (gateway multi-provider) + **My-Combo auto-rebuild** (otomatis refresh model free tiap 6 jam).

---

## Arsitektur

```
┌─────────────────────────────────────────────────────────────┐
│                    HERMES AGENT (xendeep)                   │
│  - Profil: xendeep                                          │
│  - Default model: dikontrol oleh penjaga-token              │
└──────────────────────────┬──────────────────────────────────┘
                           │ HTTP localhost:20128/v1
                           ▼
┌─────────────────────────────────────────────────────────────┐
│                      9ROUTER GATEWAY                        │
│  - Port: 20128                                              │
│  - DB: /root/.9router/db/data.sqlite                        │
│  - Provider connections: 19 (3 aktif, 16 nonaktif)          │
│  - Combos: My-Combo, combo-free, combo-safe, dll           │
└─────────────────────────────────────────────────────────────┘
```

---

## Penjaga Token (check_gateway.py)

**File**: `/root/.hermes/profiles/xendeep/scripts/check_gateway.py`
**Cron**: `0e081a8e5487` — tiap 5 menit, `--quiet`

### Alur Kerja

1. **Rebuild My-Combo** (tiap 6 jam)
   - Fetch model dari gateway `/v1/models`
   - Filter: hapus nama combo, simpan model free (`oc/`, `kc/`, mengandung `free`)
   - Urutkan prioritas (deepseek, nemotron, particle-1, dll)
   - Tulis ke `combos` table, strategy `fallback`

2. **Test Model Default**
   - Kirim prompt pendek ("Ibu kota Indonesia? Jawab singkat.")
   - Sukses → reset fail counter, coba **promote back** ke model lebih cepat

3. **Handle Error** (kalau gagal)
   - Quota habis + `retry-after` ≤ 2 jam → **TUNGGU**, jangan switch
   - Belum sampai `FAIL_THRESHOLD=2` → **TUNGGU** (anti noise)
   - Masih `COOLDOWN=15m` → **TUNGGU** (anti oscillate)

4. **Fallback ke Priority List**
   - Test urut: `My-Combo` → `combo-programming` → `combo-safe` → `combo-free`
   - Lewati `KNOWN_DEAD` & model saat ini
   - Pertama sukses → `hermes config set model.default <model>`

5. **All Failed** → Print `ALERT`, exit 1

### State Persisten (`state/penjaga-token.json`)

```json
{
  "consecutive_fails": 0,
  "switched_at": 1732771200,
  "last_switch_from": "combo-free",
  "last_switch_reason": "HTTP 429 ...",
  "current_healthy": "My-Combo"
}
```

### Konfigurasi Kunci

| Konstanta | Nilai | Fungsi |
|-----------|-------|--------|
| `FAIL_THRESHOLD` | 2 | Butuh 2 gagal berturut2 sebelum switch |
| `COOLDOWN` | 900s (15m) | Anti oscillate |
| `RETRY_PROMOTE_AFTER` | 1800s (30m) | Coba balik ke model lebih cepat |
| `MAX_WAIT_RESET` | 7200s (2h) | Tunggu kalau quota reset cepat |
| `REBUILD_INTERVAL` | 21600s (6h) | Rebuild My-Combo |

### Prioritas Model

```python
PRIORITY = [
    "My-Combo",           # 27 model free, fallback
    "combo-programming",
    "combo-safe",
    "combo-free",
]
```

### Output (quiet mode)

| Kondisi | Output | Exit Code |
|---------|--------|-----------|
| Sehat diam | (kosong) | 0 |
| Switch | `SWITCH: A -> B (reason: ...)` | 0 |
| Promote back | `PROMOTE: A -> B (reason: kembali ke model lebih cepat)` | 0 |
| Semua gagal | `ALERT: all models failed...` | 1 |

---

## 9router Database

**Path**: `/root/.9router/db/data.sqlite`

### Tabel Penting

| Tabel | Isi |
|-------|-----|
| `providerConnections` | 19 koneksi (3 aktif: openrouter/opnroute, kilocode x2) |
| `combos` | My-Combo (27 model), combo-free, combo-safe, dll |
| `settings` | `comboStrategies.My-Combo = {strategy: fallback, stickyRoundRobinLimit: 1}` |
| `usageDaily` | Pemakaian per hari (28 Nov: 230 req, $0.79) |
| `apiKeys` | xendeep-key (machineId: 3e8b9432813a3ed5) |

### Provider Aktif (isActive=1)

1. `openrouter/opnroute` — OpenRouter pool gratis
2. `kilocode/mybeesigmaone@gmail.com` — KiloCode akun 1
3. `kilocode/boyninorosal@gmail.com` — KiloCode akun 2

### Provider Nonaktif (isActive=0, 16 akun)

Semua punya `errorCode` di `data`: 429 (rate limit), 403 (forbidden), 400 (bad request), 401 (unauthorized), 404 (not found).

---

## My-Combo Auto Rebuild

**Script**: `/root/.hermes/profiles/xendeep/scripts/rebuild_mycombo.py`
**Dijalankan oleh**: `penjaga-token` (bukan cron terpisah — cron `b0e9b48cb8c7` sudah dihapus)

### Logika Rebuild

1. **Backup DB** → `/root/.9router/db/data.sqlite.bak-rebuild-<timestamp>`
2. **Fetch gateway models** → `GET /v1/models`
3. **Filter**:
   - Skip nama combo: `combo-free`, `FreeCombo`, `My-Combo`, `combo-safe`, dll
   - Keep: model dengan `free`/`gratis` di nama, atau prefix `oc/`, `kc/`
4. **Prioritaskan** (urutan tetap):
   ```
   deepseek-v4.1-flash-free
   nemotron-3.5-super-vl-free
   nemotron-3.5-lightning-free
   particle-ai/particle-1:free
   big-pickle
   seaglass-alpha-free
   hy4-flash-free
   jev-1.13-free
   ```
5. **Update DB** → `UPDATE combos SET models=?, updatedAt=? WHERE name='My-Combo'`
6. **State** → simpan `last_rebuild` ke `state/rebuild-mycombo.json`

### Hasil Terakhir (28 Nov 2026)

- **27 model** di My-Combo
- **Semua free-tier** (tidak ada model berbayar)
- **Strategy**: `fallback` (coba urut, gagal → next)
- **Live test**: OK via `baidu/ernie-5.5-flash-preview:free`

---

## Cron Jobs Aktif

| Job ID | Nama | Schedule | Fungsi |
|--------|------|----------|--------|
| `0e081a8e5487` | penjaga-token | tiap 5 menit | Watchdog utama (test model, switch, rebuild My-Combo) |
| `ee5953c86e59` | 9router-watchdog | tiap 2 menit | Restart 9router daemon kalau mati |
| `c8a8ca909b82` | 9router-daemon | - | Daemon 9router (dikelola watchdog) |
| `b39f19ff83c6` | model-catalog-watcher | - | Update katalog model |
| `54b6f224aeca` | content-creator-daemon | - | Generator konten |
| `fb1fb65dca9d` | novel-dewan-kritikus-generator | - | Generator novel via Telegram |

---

## File Penting

```
/root/.hermes/profiles/xendeep/
├── scripts/
│   ├── check_gateway.py          # Watchdog utama (penjaga-token v2.1)
│   ├── rebuild_mycombo.py        # Auto rebuild My-Combo
│   ├── live_test.py              # Test live semua combo
│   ├── deactivate_dead.py        # Nonaktifkan akun error (sudah jalan)
│   ├── analyze_9router.py        # Analisis DB 9router
│   ├── db_dump.py                # Dump settings, connections, combos
│   ├── health_summary.py         # Ringkasan kesehatan koneksi
│   └── report_9router.py         # Laporan penggunaan
├── state/
│   ├── penjaga-token.json        # State watchdog
│   └── rebuild-mycombo.json      # State rebuild (last_rebuild)
├── config.yaml                   # Hermes config (model.default, api_key)
├── SOUL.md                       # Identitas Xendeep
└── analysis-9router-2026-11-28.md # Laporan analisis lengkap
```

---

## Verifikasi Terakhir

- ✅ Syntax check: `check_gateway.py`, `rebuild_mycombo.py` — OK
- ✅ Filter logic rebuild: verified (ad-hoc test)
- ✅ DB state: My-Combo 27 model free, strategy fallback
- ✅ Live test: My-Combo OK via ernie-5.5-flash-preview:free
- ✅ Cron `0e081a8e5487` aktif tiap 5 menit
- ✅ 16 akun mati sudah `isActive=0`
- ✅ Cron redundan `b0e9b48cb8c7` dihapus

---

## Troubleshooting

### Model terus berganti-ganti (oscillate)
- Cek `COOLDOWN` (default 15m) — naikkan kalau perlu
- Cek `FAIL_THRESHOLD` — naikkan ke 3 kalau noise tinggi

### My-Combo tidak update
- Cek `state/rebuild-mycombo.json` → `last_rebuild`
- Jalankan manual: `python3 scripts/rebuild_mycombo.py`
- Cek log `penjaga-token` (cron output di `cronjob list`)

### Semua model gagal (ALERT)
- Cek kredit OpenRouter / quota Gemini
- Cek 9router daemon hidup: `ps aux | grep 9router`
- Cek `/root/.9router/watchdog.log`

### Telegram notif lambat
- Update cron job `fb1fb65dca9d` → `deliver='all'` atau `deliver='telegram:6846685643'`
- Pastikan gateway 9router tidak rate-limit (My-Combo sudah fallback)

---

## Catatan Tambahan

- **Hari ini (28 Nov)**: 230 request, $0.79 biaya, 99% gemini-3.5-flash-lite (sebelum switch ke My-Combo)
- **Puncak 27 Nov**: $7.73 (codebuddy $5.08 + gemini $2.61)
- **Target biaya harian**: ~$0 via My-Combo full free
- **Model history**: gemini-3.5-flash-lite → My-Combo → FreeCombo → My-Combo → kc/nvidia/nemotron-3-ultra-550b-a55b:free

---

## Model Registry (Klasifikasi Kanonis per Provider)

**Script**: `/root/.hermes/scripts/model_registry.py`  
**Output**: `/root/.hermes/profiles/xendeep/model_registry.md` & `model_registry.json`

### Ringkasan Provider

| Provider | Models Unik | Combos | Catatan |
|----------|-------------|--------|---------|
| **oc** (OpenCode) | 14 | 9 combos | Dominan free models, paling banyak entry |
| **kc** (KiloCode) | 9 | My-Combo | Free tier models |
| **openrouter** | 10 | 7 combos | Pool gratis + paid |
| **cbai** (CodeBuddy) | 15 | 2 combos | Programming-focused |
| **cl** | 8 | combo-free | Free models |
| **gemini** | 3 | 3 combos | Native Google |
| **ag** | 18 | audio/text/video | Gemini variants |
| **nous** | 1 | 2 combos | Tencent/Hy4 |
| **mmg** | 1 | combo-text | MiniMax |

### My-Combo (27 models, strategy=fallback) — Prioritas Urutan

| # | Model | Provider | Status |
|---|-------|----------|--------|
| 1 | nemotron-3-ultra-550b-a55b:free | **kc** | ✅ Working (~2s) |
| 2-8 | particle-1, ernie, nemotron-3.5, nemotron-3-ultra, nemotron-nano, liquid/lfm, openrouter/free | openrouter | Free pool |
| 9-16 | nemotron-nano, ernie, nemotron-3.5, nemotron-3.5-super-vl, liquid/lfm, recursive/flint, inclusionai/ling, reflection/beam | **kc** | KiloCode free |
| 17-27 | big-pickle, mimo, deepseek-v4.1, iceman, beam, flint-40b, nemotron-super-vl, jev, nemotron-lightning, hy4, seaglass | **oc** | OpenCode free |

### Cross-Provider Models (sama kanonis, beda provider = beda limit/kuota)

| Model Kanonis | Providers | Combo |
|---------------|-----------|-------|
| nemotron-3-ultra-550b-a55b:free | **kc, openrouter, cl** | My-Combo, combo-free, lowcombo |
| nemotron-3.5-lightning:free | **kc, openrouter, cl** | My-Combo, combo-free, lowcombo |
| nemotron-3-nano-omni:free | **kc, openrouter, cl** | My-Combo, combo-free, lowcombo |
| ernie-5.5-flash:free | **kc, openrouter, cl** | My-Combo, combo-free, lowcombo |
| inclusionai/ling-3.2:free | **kc, openrouter, cl** | My-Combo, combo-free, combo-text |
| liquid/lfm-3-1.7b:free | **kc, openrouter** | My-Combo, combo-free, FreeCombo |

> **Ini bukti klasifikasi per provider benar** — model sama tapi beda provider = beda entry combo = beda rate limit/kuota.

---

## Optimizer Profile (Autonomous Hermes Optimizer)

**Profil**: `optimizer` — Python/Node.js expert yang memantau, mendiagnosa, dan mengusulkan optimisasi radikal untuk seluruh ekosistem Herses.

### Komponen

| File | Fungsi |
|------|--------|
| `SOUL.md` | Identitas, metodologi OODA loop, aturan operasional |
| `scripts/optimizer_scan.py` | Full-stack scanner (Python) — 30 menit |
| `scripts/optimizer_radical.js` | Radical idea engine (Node.js) — 1 jam |
| `scripts/optimizer_report.py` | Markdown report generator |
| `skills/optimizer-profile/SKILL.md` | Skill definition |
| `state/optimizer-ideas.json` | Ranked idea backlog (16+ ideas) |
| `reports/optimizer-report-*.md` | Human-readable reports |

### Cron Jobs Optimizer

| Job ID | Nama | Schedule | Script | Delivery |
|--------|------|----------|--------|----------|
| `4d1568c51df7` | optimizer-scan | 30m | `optimizer_scan.py` | telegram:6846685643 |
| `3579d94d285c` | optimizer-radical-scan | 1h | `optimizer_radical.js` | telegram:6846685643 |

Keduanya `no_agent=True` — zero token cost.

### Idea Backlog (Current: 16 ideas)

**🚀 Radical (8):**
- Quota-Aware Model Router (very high impact)
- Semantic Context Compression via Local Embeddings (very high)
- Replace 9router polling with gRPC streaming (very high)
- Hermes as a Library, Not a Process (very high)
- Local tiny router LLM for smart model selection (high)
- Service Discovery / Config-Driven Endpoints (high)
- Provider-Agnostic Model Capability Matrix (high)
- Declarative Skill Composition YAML→Graph (high)
- Event-Driven Hermes (Webhooks > Polling) (high)
- In-process scheduler replacing system cron (medium)
- Git-backed config with semantic merge (medium)

**🔧 Practical (5):**
- Unified SSE/JSON Parser as WASM (high)
- Unified Error Handling Middleware (high)
- Shared JSON/SSE Parser Library (high)
- Provider Health Scoring & Auto-Rotation (high)
- Break Circular/Heavy Dependencies (medium)

### Nightly Git Sync (01:00 WIB)

**Cron Job**: `optimizer-nightly-sync` — runs daily at 01:00 WIB (18:00 UTC)
- Runs both optimizer scans
- Generates latest report
- Commits & pushes to GitHub (SSH)
- Delivers summary report to Telegram

**Script**: `/root/.hermes/profiles/optimizer/scripts/optimizer_nightly_sync.sh`

---

*Update: 2026-11-28 — Xendeep*
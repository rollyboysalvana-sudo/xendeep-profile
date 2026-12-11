# Gateway Router — Wiki Pengembangan
> Dasar pengembangan router gateway Xendeep. Diulas dari kasus nyata, bukan teori.
> Owner: Xendeep (orchestrator) | Eksekutor: Zork | Auditor: Yan
> Update: 2026-12-11 | Status: DRAFT v0.1

---

## 1. Apa yang Kita Punya Sekarang (fakta, bukan asumsi)

Ekosistem routing = **OmniRoute** (gateway HTTP multi-provider) + **9router**
(daemon yang menjalankan OmniRoute) + **Hermes** (konsumen di atas proxy
`localhost:20128`).

### 1.1 Data layer (sumber kebenaran)
Semua state ada di **SQLite**, bukan HTTP. Ini kunci — router kita bisa
dibangun deterministik (bisa di-audit, bisa di-replay) karena state-nya
tersimpan, bukan live-only.

```
/root/.omniroute/storage.sqlite
├── provider_connections   # tiap akun/provider: auth, backoff, is_active, priority
├── call_logs             # tiap request: status, duration, tokens, error
├── quota_snapshots       # remaining_percentage, is_exhausted, next_reset_at
├── combos               # routing combo (fallback chain per model)
├── routing_decisions     # keputusan routing yang sudah diambil
├── provider_quota_state  # token usage per window (baris 0 saat ini — kosong)
├── domain_circuit_breakers
├── quota_pools / quota_allocations
└── (13 provider aktif)
```

**Provider yang terdeteksi (13):**
`agnes, aihorde, anyapi, auggie, codebuddy-intl, cohere, freebuff,
kimi-coding, kiro, minimax-code, openrouter, veoaifree-web, zcode`

### 1.2 Statistik 24 jam terakhir (dari call_logs — bukti, bukan klaim)
| Provider | Calls | Errors | Avg Latency | Error Rate |
|---|---|---|---|---|
| agnes | 1577 | 620 | 12.8s | **39%** |
| openrouter | 390 | 152 | 7.1s | **39%** |
| cloudflare-playground | 218 | 199 | 14.1s | **91%** |
| codebuddy-intl | 174 | 29 | 1.8s | 17% |
| cohere | 102 | 41 | 3.0s | 40% |
| kiro | 102 | 61 | 0.08s | 60% |
| freebuff | 65 | 3 | 0.2s | 5% |
| **aihorde** | 63 | **0** | **0.04s** | **0%** |
| anyapi | 62 | 4 | 9.8s | 6% |
| veoaifree-web | 62 | 3 | 8.1s | 5% |

**Temuan kunci:** `aihorde` = 0 error, latency 40ms, tapi volume kecil
(63 call). `agnes` + `openrouter` = volume tinggi tapi error 39%. Ini persis
masalah yang Quota-Aware Router selesaikan.

### 1.3 Quota snapshot (sumber routing)
`quota_snapshots` menyimpan `remaining_percentage` per window. Contoh live:
- `kiro` credit → **0% exhausted** (reset 2027)
- `codebuddy-intl` Bonus Pack → 55% (reset 2026-12-17)
- `openrouter` free_daily → 100% (reset besok 00:00)

**Window jenis-jenis:** `credit`, `credits`, `free_daily`, `free_rpm`,
`Monthly`, `Bonus Pack` — tiap provider punya window berbeda.

### 1.4 Komponen router yang SUDAH dibangun (ini session)
| Komponen | File | Fungsi |
|---|---|---|
| Provider health scoring | `kanban_mods/provider_health.py` | health score 0-100 per provider (error_rate + backoff + latency) |
| **Quota-aware router** | `kanban_mods/quota_router.py` | composite route score + ranked recommendation |
| JSON/SSE parser | `kanban_mods/json_sse.py` | parse aman, SSE stream |
| Error middleware | `kanban_mods/error_middleware.py` | safe_endpoint decorator |
| Semantic index | `kanban_mods/semantic_index.py` | context compression (FSS5+vector) |

Semua **read-only terhadap produksi** — hanya baca DB, output ke report JSON.
Aman: tidak ada yang menulis ke `provider_connections` atau mengubah combo.

---

## 2. Kasus Nyata yang Mengemban Desain (kondisi-kasus)

Ini bagian penting: router bukan dibangun dari arsitektur ideal, tapi dari
**kasus yang benar-benar terjadi**. Tiap kasus = 1 requirement.

### Kasus A: Provider error tinggi tapi masih di-routing
**Fakta:** `cloudflare-playground` error 91%, tapi masih muncul di combo
fallback. Request yang jatuh ke sana hampir pasti gagal.
**Requirement:** Router harus **menurunkan bobot provider ber-error**, bukan
hanya buang saat exhausted.
**Sinyal:** `error_rate_24h` di call_logs + `backoff_level`.

### Kasus B: Quota habis tapi reset belum
**Fakta:** `kiro` credit = 0% exhausted, reset 2027. Tapi `kiro` masih
`is_active=1`. Router tidak tahu ini = "jangan pakai sampai 2027".
**Requirement:** `is_exhausted` dari quota_snapshots harus **hard-block**
provider sampai `next_reset_at`.
**Sinyal:** `quota_snapshots.is_exhausted`.

### Kasus C: Volume tinggi = proxy, bukan pilihan sadar
**Fakta:** `agnes` (1577 call) + `openrouter` (390 call) = 70% traffic,
tapi error 39% masing-masing. Ini karena fallback chain tidak aware quota.
**Requirement:** Distribusi beban berdasarkan **health + quota sisa**, bukan
hanya prioritas static di combo.
**Sinyal:** composite score (Kasus A+B digabung).

### Kasus D: Latency spike
**Fakta:** `anyapi` avg 9.8s, `veoaifree-web` 8.1s, vs `aihorde` 40ms.
**Requirement:** Penalti latency di route score (sudah ada di
`_score()`: >15s = -10). Perlu tuning threshold per-provider.

### Kasus E: `provider_quota_state` kosong (0 baris)
**Fakta:** Tabel ini dimaksudkan untuk token usage per window, tapi kosong.
**Requirement:** Fill pipeline — tiap request yang sukses, update
`provider_quota_state` (tokens_used, window_start). Ini gap yang harus
diisi sebelum router bisa predict exhaustion.

---

## 3. Desain Router (komponen + alur)

### 3.1 Route Score (sudah di quota_router.py)
```
score = 100
  - (1 - remaining_pct/100) * 40   # quota penalty (max 40)
  - error_rate_24h * 30            # error penalty (max 30)
  - min(backoff_level*10, 30)      # backoff penalty
  - 10 if avg_latency > 15s        # latency penalty
hard-block: is_exhausted → status="exhausted" (ga masuk ranking routable)
```

### 3.2 Klasifikasi hasil
| Status | Arti | Aksi |
|---|---|---|
| `route` (score≥80) | sehat + quota cukup | pakai sebagai primary |
| `fallback` (50-79) | degradasi tapi masih jalan | fallback chain |
| `avoid` (<50) | bermasalah | jangan routing, kecuali semua avoid |
| `exhausted` | quota habis hard | skip sampai next_reset_at |
| `inactive` | is_active=0 | skip |

### 3.3 Alur pengembangan (fases)
```
Fase 1 (DONE): Read-only decision layer
  → quota_router.py hitung skor + ranked report
  → cron 2h update report
  → /api/quota-router di kanban 8081

Fase 2 (NEXT): Fill the gap
  → provider_quota_state pipeline (Kasus E)
  → predict exhaustion (moving average 30m)
  → pre-warm: siapkan fallback SEBELUM quota habis

Fase 3: Apply to production
  → tulis rekomendasi ke combos (auto-reorder fallback)
  → circuit breaker per provider
  → alert Telegram saat provider turun (bukan cron pasif)

Fase 4: Self-tuning
  → learning rate dari call_logs (per-provider)
  → A/B: bandingkan route score vs hasil aktual
  → rollback otomatis jika score meleset
```

---

## 4. Keputusan Desain (dengan alasannya)

| # | Keputusan | Kenapa |
|---|---|---|
| 1 | **Read-only dulu (Fase 1-2)** | Router yang salah = seluruh gateway down. Baca dulu, tulis nanti. |
| 2 | **SQLite bukan HTTP** | Deterministik + auditable + bisa di-replay untuk audit. |
| 3 | **Composite score** (bukan 1 sinyal) | Provider jarang mati karena 1 faktor. Quota+error+backoff+latency. |
| 4 | **Hard-block exhausted** | Quota 0% = ga bisa dipakai, apapun skornya. |
| 5 | **Report JSON, bukan live** | Cron 2h cukup — quota ga berubah tiap detik. Hemat token. |
| 6 | **Tidak sentuh combos di Fase 1-2** | combos = produksi. Ubah hanya di Fase 3, dengan rollback. |

---

## 5. Risiko + Mitigasi

| Risiko | Dampak | Mitigasi |
|---|---|---|
| Skor salah → routing jelek | gateway down | Read-only dulu; validasi A/B di Fase 4 |
| DB lock (SQLite) | baca gagal | `mode=ro` + WAL; retry 3x backoff |
| Quota snapshot basi | over-route ke exhausted | check `next_reset_at` + freshness < 5m |
| provider_quota_state kosong | ga bisa predict | Fase 2: fill pipeline dari call_logs |
| Threshold tuning | over/under penalty | config-driven, per-provider override |
| Auto-write combos (Fase 3) | produksi rusak | dry-run mode + git-backed config + rollback |

---

## 6. Roadmap Proyek (masuk daftar rencana kerja)

| ID | Item | Fase | Prioritas |
|---|---|---|---|
| R-GW-01 | provider_quota_state fill pipeline | 2 | HIGH |
| R-GW-02 | Exhaustion predictor (moving avg 30m) | 2 | HIGH |
| R-GW-03 | Pre-warm fallback (siap sebelum quota habis) | 2 | MED |
| R-GW-04 | Circuit breaker per provider | 3 | HIGH |
| R-GW-05 | Auto-reorder combos dari route score | 3 | HIGH |
| R-GW-06 | Alert Telegram (proaktif, bukan cron pasif) | 3 | MED |
| R-GW-07 | Dry-run + rollback auto (config git-backed) | 3 | HIGH |
| R-GW-08 | Self-tuning (learning rate + A/B) | 4 | LOW |

**Fase 1 = DONE** (quota_router.py + cron + endpoint live).
**Fase 2 = DONE** (R-GW-01/02/03) — implementasi:
- `provider_quota_fill.py` — backfill + ongoing, 0→85 baris, idempotent (cron 30m)
- `exhaustion_predictor.py` — predicted_exhausted_at + pre_warm flag (cron 2h)
- `prewarm_fallback.py` — rekomendasi fallback (read-only, belum auto-reorder)
- Endpoint `/api/quota-router` = 3-in-1 (quota + exhaustion + prewarm)
- Cron: `05e357527ac7` (fill 30m) + `950aa0304df0` (predictor+prewarm 2h)

**Fase 3 = project selanjutnya** (R-GW-04/05/06/07): circuit breaker,
auto-reorder combos, alert Telegram proaktif, dry-run+rollback.

---

## 7. Verifikasi (standar proyek)
- `python3 -m py_compile kanban_mods/quota_router.py`
- `python3 kanban_mods/quota_router.py` → exit 0, report JSON valid
- `curl -s localhost:8081/api/quota-router` → `primary_recommendation` ada
- DB baca pakai `file:...?mode=ro` (bukti read-only)
- Tiap fase: dry-run sebelum auto-write

---

## 8. Referensi
- Data: `/root/.omniroute/storage.sqlite`
- Skill: `provider-management-db`, `quota-aware-routing`, `9router-management`
- Optimizer backlog: `state/optimizer-ideas.json` (idea #3 Quota-Aware Model Router)
- Server: kanban 8081 (`/root/kanban_board_dalang.py`)
- Cron: `quota-router-scan` (a797a1a1f16d, 2h), `provider-health-scan` (6h)

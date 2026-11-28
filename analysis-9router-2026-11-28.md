# Analisa 9router — 28 Nov 2026

Sumber: `/root/.9router/db/data.sqlite` (settings, providerConnections, combos, usageDaily)

## 1. Kesehatan akun (20 koneksi, semua isActive=1)

| Provider | Akun | Error | Status |
|---|---|---|---|
| codebuddy-intl | Acc 1-4 | 429 code 14018 "Credits exhausted" | 4/4 MATI |
| anthropic | deep seek, roell | 400 "credit balance too low" | 2/2 MATI |
| antigravity | 2 akun | 403 | 2/2 MATI |
| qoder | 2 akun | 403 code 112 pricing | 2/2 MATI |
| gemini | Gemini, rolly | 429 quota + 401 "service account deleted" | 2/2 MATI |
| gemini-cli | ragatamasalvana | 403 | MATI |
| kimi | Account 1 | 403 "subscription tidak akses Kimi Code" | MATI |
| cline | ninorosalv | 402 "balance $0.00" | MATI |
| minimax-code-global | Account 1 | 429 "insufficient balance (1008)" | MATI |
| openrouter | opnroute | 404 / 429 free-per-day | MATI |
| **kilocode** | 2 akun | errorCode=null, testStatus=active | **HIDUP** |
| **opencode** | (pool gratis oc/*) | dipakai live-test, sukses | **HIDUP** |

Kesimpulan: 18 dari 20 akun berbayar/oauth sudah mati. Yang tersisa hidup hanya
kilocode + pool free opencode.

## 2. Pemborosan hari ini (2026-11-28)

```
req=230  cost=$0.79
gemini:     213 req  prompt=10.498.095  cached=9.040.235  cost=$0.7833  (99% biaya)
opencode:    12 req  prompt=394.347     cost=$0.0054
openrouter:   5 req  prompt=313.382     cost=$0
```

Model dominan: `gemini-3.5-flash-lite` 213 req. Cache-hit 86% (9.0M/10.5M) —
bagus, tapi tetap bayar $0.78 sehari padahal ada pool gratis yang belum dipakai
maksimal.

Riwayat: 25 Nov $1.16 → 26 Nov $3.57 → 27 Nov $7.73 → 28 Nov $0.79.
27 Nov = puncak boros ($7.73, 1.187 req, codebuddy 281 req $5.08 + gemini 766 req $2.61).

## 3. Struktur combo

| Combo | Model | Free-tagged |
|---|---|---|
| My-Combo | 97 | 17 |
| combo-free | 25 | 24 |
| combo-text | 20 | 7 |
| 1Codebuddy | 15 | 0 |
| combo-audio/video | 15 | 0-1 |
| combo-programming | 14 | 6 |
| lowcombo | 14 | 13 |
| 001-Text | 9 | 8 |
| combo-safe | 7 | 7 |
| FreeCombo | 4 | 4 |

**My-Combo = masalah utama.** 97 entry, ~80 di antaranya mati (codebuddy,
anthropic, antigravity, qoder). Strategi `round-robin` stickyLimit=1 + `autoSwitch=true`
artinya router mencoba entry mati satu per satu sampai nemu yang hidup →
latency naik, request gagal berulang, dan backoffLevel naik ke 15 di semua akun mati.

## 4. Bukti live test (bukan teori)

```
combo-free   -> OK via deepseek-v4.1-flash-free
My-Combo     -> OK via particle-ai/particle-1:free
combo-safe   -> OK via deepseek-v4.1-flash-free
lowcombo     -> OK via deepseek-v4.1-flash-free
```

Semua combo masih bisa jawab — tapi hanya lewat entry free. Entry berbayar
di My-Combo tidak pernah kepakai karena sudah mati duluan.

## 5. Prioritas perbaikan (satu utama)

**UTAMA: pangkas My-Combo jadi free-first + buang 80 entry mati.**

Sub-langkah:
1. Backup DB: `cp data.sqlite data.sqlite.bak-$(date +%s)`
2. Susun ulang `combos.models` My-Combo: 17 entry free di depan, akun hidup
   (kilocode) sesudahnya, buang semua `cbai/*`, `anthropic/*`, `ag/*`, `qd/*`,
   `kimi/*`, `mmg/*` sampai kredit diisi.
3. Set `comboStrategies.My-Combo` → `strategy: fallback`, `autoSwitch: true`
   (bukan round-robin) supaya entry pertama dipakai sampai gagal, tidak
   menyebar request ke akun mati.
4. Turunkan biaya: default Hermes ke `combo-free` untuk chat harian,
   `gemini/gemini-3.5-flash-lite` hanya untuk tugas reasoning berat.

Sekunder:
- Hapus/isActive=0 untuk akun mati (antigravity 403, qoder 403, kimi 403,
  cline 402, gemini rolly 401) — kurangi noise backoff.
- Isi ulang kredit codebuddy atau lepas dari combo (4 akun = 4 sumber error 429).
- openrouter 429 free-per-day → butuh topup $10 untuk unlock 1000 req/hari.

## 6. Biaya nyata

$0.78/hari untuk 230 request (~$0.0034/req). Kalau pool free dipakai penuh,
biaya bisa turun ke ~$0 karena combo-free sudah terbukti hidup.

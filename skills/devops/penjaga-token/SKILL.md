---
name: penjaga-token
description: Watchdog kesehatan & kuota model di gateway localhost:20128 — fallback otomatis dengan hysteresis, promosi balik ke model cepat, dan mode senyap untuk cron.
---

# Penjaga Token Gateway

## Tujuan
Memastikan Hermes selalu menggunakan model AI tercepat yang masih punya kuota di gateway `localhost:20128`. Jika model utama habis kuota atau down, skill ini otomatis fallback ke model cadangan; jika pulih, otomatis naik kembali ke model tercepat.

## Kapan Dipakai
- Model default tidak merespons atau kena rate-limit (429)
- Memilih model tercepat yang masih punya kuota
- Monitoring berkala gateway lokal (via cron watchdog)

## Model Priority (tercepat → terlambat)

| Rank | Model | Tier | Latensi | TPS | Konteks | Catatan |
|------|-------|------|---------|-----|---------|---------|
| 1 | `gemini/gemini-3.5-flash-lite` | flash | ~1.0s | **139** | 1M | ⭐ Paling cepat |
| 2 | `gemini/gemini-3-flash-preview` | flash | ~1.3s | **133** | 1M | Hampir sama cepat |
| 3 | `cbai/deepseek-v4.1-flash` | flash | ~1.3s | **61** | 1M | Stabil, konteks besar |
| 4 | `combo-programming` | combo | ~1.2s | **32** | 200K | Khusus coding |
| 5 | `cbai/glm-5.2` | pro | ~1.8s | **35** | 1M | Konteks 1M |
| 6 | `cbai/minimax-m3` | flash | ~2.0s | **39** | 1M | Cukup cepat |
| 7 | `1Codebuddy` | combo | ~1.2s | **34** | 128K | Alternatif combo |
| 8 | `My-Combo` | combo | variable | variable | 128K | Aggregate (sering timeout) |

## Cara Pakai

### 1. Cek manual (verbose)
```bash
python3 ~/.hermes/profiles/xendeep/scripts/check_gateway.py --verbose
```

### 2. Cron watchdog (mode senyap — hanya bicara saat ada aksi)
```bash
# Sudah terdaftar sebagai cron job 'penjaga-token' (*/5 * * * *), no_agent, deliver=all
```

State tersimpan di `~/.hermes/profiles/xendeep/state/penjaga-token.json` (consecutive_fails, switched_at, last_switch_reason).

## Perilaku v2 (anti-flap, anti-spam, self-healing)

| Fitur | Nilai | Tujuan |
|-------|-------|--------|
| `FAIL_THRESHOLD` | 2 | Butuh 2x gagal berturut-turut sebelum switch (anti noise) |
| `RETRY_PROMOTE_AFTER` | 1800s | Jika model lambat sehat 30 menit, coba naik ke model lebih cepat |
| `MAX_WAIT_RESET` | 7200s | 429 dengan retry-after ≤ 2 jam → tunggu, jangan switch |
| `COOLDOWN` | 900s | Anti switch bolak-balik dalam 15 menit |
| `KNOWN_DEAD` | list | Model yang diketahui mati (ag/*, openrouter free, combo-free, oc/*) langsung di-skip |

## Output Script
- *(kosong)* → model sehat, diam (mode cron)
- `OK: model=X lat=Ys ans=...` → verbose saja
- `WAIT: quota habis, reset dalam X jam` → verbose saja; tunggu, tidak switch
- `RETRY: gagal 1/2` → verbose saja; menunggu konfirmasi kegagalan
- `SWITCH: model=A -> model=B (reason: ...)` → fallback berhasil — **dikirim notifikasi**
- `PROMOTE: model=A -> model=B (reason: kembali ke model lebih cepat)` → recovery — **dikirim notifikasi**
- `ALERT: all models failed` → semua gagal — **dikirim notifikasi**

## Troubleshooting
- HTTP 429 → rate limit / free quota habis → cek header `retry-after`; jika ≤ 2 jam, tunggu, jangan switch
- HTTP 503 → upstream down → coba lagi nanti
- HTTP 400 "model unavailable" → model tidak tersedia di upstream → skip ke model berikutnya
- Timeout → network atau upstream lambat → coba model lain
- SSE streaming: respons gateway bisa berupa stream SSE walau tidak diminta. Parser script harus handle kedua format (JSON dan `data:` chunks).
- Gateway (localhost:20128) tidak punya endpoint kuota publik (`/api/*` butuh login dashboard); kuota diukur dengan test call kecil (max_tokens=20).
- `hermes` di PATH memicu error proot — **selalu pakai path absolut** `/opt/hermes-agent/bin/hermes` (BERULANG: dipakai di v1 script, ketahuan saat test fallback).
- Endpoint `/v1/models` terbuka tanpa auth; `/v1/chat/completions` butuh Bearer key dari config.yaml.
- State file `state/penjaga-token.json` jika korup → script otomatis reset ke default (consecutive_fails=0) dan lanjut.

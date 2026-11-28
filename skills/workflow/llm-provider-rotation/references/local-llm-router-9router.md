# Local LLM Router (9router) — Operasional & Troubleshooting

9router adalah gateway lokal (OpenAI-compatible) yang mengelola rotasi model, fallback, dan sirkulasi token.

---

## Port & Endpoint

- **API Endpoint:** `http://127.0.0.1:20128/v1`
- **Dashboard UI:** `http://127.0.0.1:20128/` (Akses via tunnel Cloudflare yang tertera di log/settings).

---

## Port 9119 Conflict (Dashboard vs Serve)

Hermes memiliki dua mode server:
1. `hermes dashboard` (Web UI + API)
2. `hermes serve` (Headless API only, no Web UI)

Keduanya default ke port **9119**. 

**Gejala Masalah:** Buka browser ke port dashboard tapi muncul JSON:
`{"error":"Headless backend (hermes serve): web UI disabled — use hermes dashboard for the browser UI."}`

**Solusi:**
`hermes serve` sedang mengunci port 9119. Matikan `serve` dan nyalakan `dashboard`:

```bash
# 1. Cari & matikan proses serve/dashboard lama
ps aux | grep -E "hermes.*dashboard|hermes.*serve" | grep -v grep
pkill -9 -f "hermes serve"
pkill -9 -f "hermes dashboard"

# 2. Jalankan dashboard (skip-build menghemat RAM di Termux)
hermes dashboard --port 9119 --skip-build &
```

---

## Manajemen Proses

```bash
# Start 9router
cd /root/.nvm/versions/node/v26.13.1/lib/node_modules/9router/app
node custom-server.js &

# Stop 9router
pkill -f "node custom-server.js"
```

---

## Provider Priority & Fallback

Priority (di tabel `providerConnections`):
- `1` = Paling utama.
- Semakin besar angka, semakin rendah prioritas.

9router akan mencoba provider prioritas 1 dulu. Jika limit/error, dia lompat ke prioritas 2, dst. Dalam satu provider (mis. `codebuddy-intl`), dia akan melakukan *round-robin* antar akun (Account 1, Account 2).

---

## Troubleshooting

- **"usage exceeds frequency limit":** 9router akan otomatis skip ke model berikutnya dalam `My-Combo`. Cek log di UI atau `usageHistory` untuk melihat model mana yang sedang "lelah".
- **"401 Invalid API Key" di Hermes:** Cek apakah profile Hermes menggunakan `base_url` 9router (20128) tapi `api_key`-nya salah. 9router butuh API key miliknya sendiri (lihat tabel `apiKeys` di SQLite), bukan API key OpenRouter.
- **Connection Refused:** 9router belum jalan. Jalankan `node custom-server.js` di folder app-nya.

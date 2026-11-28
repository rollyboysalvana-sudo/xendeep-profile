# Analisis Sumber 9router (GitHub decolua/9router)

Repo: https://github.com/decolua/9router — clone: `git clone --depth 1` ke `/tmp/opencode/9router` (30 MB, 2024 file).

## Peta struktur

| Direktori | Peran |
|---|---|
| `open-sse/services/` | **Inti routing**: `combo.js` (rotasi combo), `accountFallback.js` (rollback akun), `systemoneRouter.js` (smart router), `emptyFailover.js`, `browserPool.js` |
| `open-sse/executors/` | Adapter per provider (`codebuddy-intl.js`, `antigravity.js`, `azure.js`, `bedrock.js`, `chatgpt-web/`) |
| `open-sse/providers/` | Registry provider (openrouter, poolside, tokenrouter, dll) |
| `open-sse/config/` | `errorConfig.js` (ERROR_RULES, BACKOFF_CONFIG), `providers.js`, `models.js` |
| `src/mitm/` | MITM proxy (mengintersepsi tool CLI → alias model) |
| `src/app/api/` | Next.js API routes (auth, combos, proxy-pools, cli-tools) |
| `cli/` | CLI + tray (menus: `combos.js`, `providers.js`, `settings.js`) |
| `skills/` | Skill-pack per capability: `9router`, `-chat`, `-embeddings`, `-image`, `-stt`, `-tts`, `-video`, `-web-fetch`, `-web-search` |

## Alur request (urutan keputusan)

```
1. masuk → 9router (127.0.0.1:20128/v1)
2. deteksi model: combo? (tanpa "/") → handleComboChat()
3. systemoneRouter → smart choice (sticky session 2 jam TTL, prompt cache)
4. combo strategy: fallback | round-robin | smart
   - getRotatedModels(): index per-combo, stickyRoundRobinLimit=N
   - detectRequiredCapabilities(body): vision/pdf/audioInput/videoInput
     → reorderByCapabilities() float model yang cocok ke depan (tier 0/1/2)
5. loop model → handleSingleModel()
6. success tapi 2xx? → peekComboResponse() — stream SSE di-peek dulu;
   empty content → lanjut model berikutnya (rollback)
7. gagal → checkFallbackError(status, text, backoffLevel, provider)
   - ERROR_RULES top-to-bottom: match text dulu, lalu status
   - backoff: 1s → 2s → 4s → max 4m (exponential)
   - requestScoped (400 context overflow/400 validation) → TANPA cooldown akun
   - shouldFallback=true → pakai akun berikutnya
8. akun keluar dari pool kalau rateLimitedUntil > now (filterAvailableAccounts)
```

## Detail penting yang sering dilupakan

- **Dua pertanyaan berbeda**: `shouldFallback` = "akun ini rusak?" (rotasi akun); `requestScoped` = "request ini ditolak?" (rotasi combo). 400 = request bermasalah, akun tetap sehat.
- **2xx ≠ sukses** — Gemini abort (MALFORMED_FUNCTION_CALL) balikin 200 + stream kosong. Wajib `peekStreamForContent`.
- **HARD_CAPS** = `vision, pdf, audioInput, videoInput` (hilang = data hilang). Soft (search) = degradasi fitur saja.
- **Sticky session smart**: `comboSessionModelStore` Map, TTL 2 jam, max 5000 entri (prune otomatis). Nyalakan supaya prompt cache hangat — pindah model = cache dingin.
- **Round-robin state** in-memory per nama combo (`comboRotationState` Map), reset via `resetComboRotation()`.
- **`comboStrategies`** per-key di `settings.data` JSON (`{"strategy","stickyRoundRobinLimit","comboName"}`) — belum tentu dipakai combo tertentu kalau nama tidak cocok.
- **`capacityAdapter`**: `vision.roundRobin: true`, `audioInput.roundRobin: true` — rotasi terpisah utk tiap modality.

## Schema DB (data.sqlite)

`_meta, settings, providerConnections, providerNodes, proxyPools, apiKeys, combos, kv, usageHistory, usageDaily, requestDetails`

`combos`: `id, name UNIQUE, kind, models (JSON array string), createdAt, updatedAt`
`settings` (id=1) `data` JSON berisi: `fallbackStrategy, comboStrategy, providerStrategies{<provider>:{fallbackStrategy,stickyRoundRobinLimit}}, capacityAdapter{vision,audioInput}, comboStrategies{}, providerThinking, tunnelUrl, ...`

## Cara pakai pengetahuan ini

Untuk pisah combo text/audio/video:
1. Buat 3 row di `combos` (name: `combo-text`, `combo-audio`, `combo-video`, `kind` bisa diisi tipe capability).
2. Isi `models` masing-masing dengan model yang kapabilitasnya cocok (audio → model audioInput, video → model video/vision-heavy).
3. Client panggil nama combo (`model: "combo-text"`), NAMA TIDAK ADA `/` → masuk jalur combo.
4. Untuk strategi per combo: `UPDATE settings SET data = json_set(data, '$.comboStrategies.combo-text', json('{"strategy":"round-robin","stickyRoundRobinLimit":1}'))` — verifikasi jalur terpakai via log `COMBO`.

Untuk modifikasi kode langsung: patch `open-sse/services/combo.js` (round-robin/getRotatedModels) & `accountFallback.js` (checkFallbackError) — build via `cli/scripts/build-cli.js` / `buildMitm.js`.

# Peta Setup: "cuma database atau yang lain?"

Jawaban singkat untuk pertanyaan user yang sama: **lebih dari database.** Setup 9router + Hermes di `/root` terdiri dari 5 lapis.

## 1. Database gateway (state runtime)

| Path | Isi |
|------|-----|
| `/root/.9router/db/data.sqlite` | Sumber kebenaran 9router: tabel `settings` (strategi), `combos` (My-Combo, combo-free, combo-text, …), `providerConnections`, `apiKeys`, `usageHistory`, `usageDaily`, `requestDetails` |
| `/root/.hermes/state.db` (+ `-wal`, `-shm`) | Sesi, system_prompt, state Hermes |
| `/root/.hermes/kanban.db` | Task board; `kanban.db.dispatch.lock`, `.init.lock` |
| `/root/.hermes/projects.db` | Metadata project |
| `/root/.hermes/divisi.json`, `subasisten.json` | Struktur divisi + sub-asisten |

## 2. Konfigurasi (bukan DB)

- `/root/.hermes/config.yaml` — `custom_providers` (base_url 9router, api_key, `model`, list `models`), `model.default`, `fallback_model`, cron, gateway. Banyak backup `config.yaml.bak.*` — jangan sentuh.
- `/root/.hermes/SOUL.md` — persona asisten utama (Zork).
- `/root/.hermes/profiles/<name>/` — skill, plugin, cron, memories per profil (novel, webtovel, yan, bao, tutu).
- `/root/.hermes/cron/`, `memories/`, `skills/`, `plugins/`, `hooks/`, `gateway/`.
- `/root/.hermes/context_length_cache.yaml`, `provider_models_cache.json`, `models_dev_cache.json` — cache, boleh regen.

## 3. Script otomasi `/root/*.py`

- **Organisasi asisten:** `katalog_skill.py`, `swot.py`, `subasisten.py`, `pabrik_divisi.py`, `template_divisi.py`, `desain_skill.py`
- **Penerbitan/monitoring:** `kawal_penerbitan.py`, `aktivitas_asisten.py`, `analisa_perkembangan.py`, `rangkum_aktivitas.py`, `rangkum_semua.py`, `pantau_token.py`
- **Combo/gateway:** `buat_combo_extra.py`, `ops_combo_safe.py`, `cek_model.py`, `9router_mini_demo.py`
- **Ebook/video:** `buat_epub.py`, `buat_pdf_naskah.py`, `buat_cover*.py`, `buat_sampul.py`, `buat_shorts.py`
- **Telegram:** `tg_check.py`, `tg_getme.py`, `tg_makegroup.py`, `tg_send.py`, `tg_updates.py`
- Wrapper shell: `start_xiaochen.sh`, `tulis_naskah.sh`, `tulis_part2-4.sh`, `kirim_laporan_aktivitas.sh`

## 4. Aset & laporan

`/root/konten/`, `/root/novel/`, `/root/divisi-penerbitan/`, `/root/riset-algoritma/`, `/root/multi-gateway/`, `*.pdf` (laporan aktivitas), `*.md` (KONSEP-*, RENCANA-SUB-ASISTEN, ATURAN-SKILL), `kanban-board.html` + screenshot.

## 5. Environment

- Python venv `/root/.venv-pdf` — reportlab, pypdf, playwright+chromium (system python PEP 668, jangan pip ke sana).
- Node `v26.13.1` via nvm; binary `9router` di `/root/.nvm/versions/node/v26.13.1/bin/9router`.

## Cara audit cepat (tanpa baca isi)

```bash
ls -F /root/ ; ls -F /root/.hermes/          # inventaris dua level
ps aux | grep 9router                        # gateway hidup?
grep -n "custom_providers\|model:" /root/.hermes/config.yaml | head
```

Laporkan berlapis (DB → config → script → aset → env), bukan sekadar "database". Satu baris per lapis.

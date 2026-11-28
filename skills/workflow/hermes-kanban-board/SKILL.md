---
name: hermes-kanban-board
description: Use when the user wants a visual drag-and-drop board for Hermes kanban tasks (which has no web UI of its own). Builds a single-file HTML board reading ~/.hermes/kanban.db directly, with a stdlib HTTP server for persistence.
---

# Hermes Kanban — Board Drag & Drop

Hermes `kanban` CLI punya DB SQLite tapi **tidak punya web UI**. Skill ini bikin board visual single-file yang baca DB langsung.

**Script siap pakai:** `/root/kanban_board.py`

---

## Kapan pakai

- User minta "tampilan grafis" / "drag and drop" untuk kanban Hermes
- User mau lihat tugas multi-profile secara visual
- Jangan pakai kalau cukup CLI: `hermes kanban list`, `hermes kanban stats`

---

## Struktur DB (verifikasi: `PRAGMA table_info(tasks)`)

DB: `~/.hermes/kanban.db` · tabel `tasks`

Kolom penting:
```
id TEXT            -- 't_' + 8 hex
title TEXT
body TEXT
assignee TEXT
status TEXT        -- triage|todo|scheduled|ready|running|blocked|done
priority INTEGER
created_at INTEGER -- unix epoch
completed_at INTEGER
```

Tabel lain: `task_comments`, `task_events`, `task_links`, `task_attachments`, `task_runs`, `kanban_notify_subs`

**Status valid (7):** `triage`, `todo`, `scheduled`, `ready`, `running`, `blocked`, `done`

---

## Cara pakai script

```bash
# mode statis: tulis ~/kanban-board.html (drag jalan tapi tidak tersimpan)
/root/.venv-pdf/bin/python /root/kanban_board.py

# mode server: drag/tambah/hapus nulis ke kanban.db
/root/.venv-pdf/bin/python /root/kanban_board.py --serve
```

Server bind `0.0.0.0:8765`. Akses dari HP: `http://<IP-lokal>:8765`
Cek IP: `hostname -I`

---

## Endpoint API

| Method | Path | Body | Fungsi |
|---|---|---|---|
| GET | `/` | — | HTML board |
| GET | `/api/tasks` | — | JSON semua tugas |
| POST | `/api/pindah` | `{"id","status"}` | ubah status (drag) |
| POST | `/api/tambah` | `{"title","status"}` | buat tugas |
| POST | `/api/hapus` | `{"id"}` | hapus tugas |

SQL inti:
```python
# pindah
con.execute("UPDATE tasks SET status=? WHERE id=?", (status, tid))
# tambah
con.execute("INSERT INTO tasks (id,title,status,priority,created_at,created_by) "
            "VALUES (?,?,?,?,?,?)",
            ("t_"+uuid.uuid4().hex[:8], judul, status, 0, int(time.time()), "board"))
# hapus
con.execute("DELETE FROM tasks WHERE id=?", (tid,))
```

---

## VERIFIKASI — jangan skip

Setelah ubah apa pun, tes lewat DB, bukan lewat mata:

```bash
curl -s -X POST -H "Content-Type: application/json" \
  -d '{"title":"Tes","status":"todo"}' http://127.0.0.1:8765/api/tambah
hermes kanban list | head -5     # tugas baru HARUS muncul
```

Kalau CLI lihat perubahan → board dan CLI satu sumber kebenaran. Kalau tidak → query salah.

---

## PITFALLS

**1. `hermes kanban create "..."` tanpa argumen lain langsung masuk `ready`, bukan `todo`.**
Jangan kaget kalau `--status` tidak ada; pakai API `/api/tambah` kalau butuh status spesifik.

**2. Jangan `rm tasks` — pakai `DELETE ... WHERE id=?`.** Tabel lain (`task_comments`, `task_events`) punya FK; hapus baris tasks saja, sisanya yatim tapi tidak bikin board rusak.

**3. Screenshot: kolom kepotong bukan bug.** Board scroll horizontal. Set viewport ≥ 2200px biar 7 kolom kelihatan semua. Model vision sering salah lapor "counter salah" padahal cuma overflow.

**4. Playwright butuh lib sistem.** `pip install playwright` saja tidak cukup:
```bash
playwright install chromium
apt-get install -y libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 libxkbcommon0 \
  libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 libpango-1.0-0 \
  libcairo2 libasound2 libnss3 libnspr4
```
Error `libatk-1.0.so.0: cannot open shared object file` = belum apt install.

**5. Jangan jalankan dua server di port sama.** `pkill -f kanban_board.py` dulu. `pkill` balik exit -15 — itu normal, bukan gagal.

**6. `ss -tlnp` tidak ada di proot Termux.** Pakai `curl -s -o /dev/null -w "%{http_code}" http://127.0.0.1:PORT` buat cek port hidup.

---

## Tema visual

Board default sudah pakai palet **9Router** (krem `#fdfaf6` + brand karang `#e56a4a`, font Inter, auto dark mode).

Mau tema lain? Baca CSS sumbernya langsung, jangan tebak:
```bash
curl -s http://127.0.0.1:20128/dashboard | grep -o 'href="[^"]*\.css"'
curl -s <css-url> | grep -o -E '\-\-color-[a-z-]+:[^;]+' | sort -u
```

Variabel penting 9Router: `--color-bg`, `--color-bg-alt`, `--color-surface`, `--color-border`, `--color-brand-{100..500}`, `--color-text-main`, `--color-text-muted`, `--shadow-warm`

---

## Alternatif yang DITOLAK (dan alasannya)

| Tool | Kenapa tidak dipakai |
|---|---|
| Vikunja | single binary Go 43MB + SQLite — bagus, tapi duplikat DB |
| Kan (Trello clone) | butuh Postgres + Next.js 16 + pnpm, ~2GB RAM |
| Planka | Node + Postgres |
| Wekan | Meteor + MongoDB, 670MB |
| Plane | Jira clone, Postgres + Redis |
| `hermes dashboard` | tidak punya view kanban, dan bind non-loopback butuh auth |

Alasan utama bikin sendiri: **board baca `kanban.db` yang sudah ada** — nol duplikasi data, nol dependency, ~200 baris Python stdlib. CLI tetap otaknya, board cuma muka.

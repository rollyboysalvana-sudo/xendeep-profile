# Kanban Board Web UI — drag & drop di atas `hermes kanban`

Ketika user minta **tampilan grafis** untuk mengelola profile/tugas dan secara eksplisit minta **drag & drop**, jangan buru-buru pasang project-management lengkap. Hermes sudah punya otak kanban; yang kurang hanya muka. Bikin muka sendiri — ~300 baris Python stdlib, nol dependency, nol memori tambahan.

Teruji: 7 kolom, drag & drop + tambah + hapus menulis balik ke `~/.hermes/kanban.db`, masing-masing dibuktikan dengan `hermes kanban list` yang langsung berubah.

---

## Langkah 0 — periksa yang sudah ada, jangan install dulu

```bash
/opt/hermes-agent/bin/hermes kanban --help          # sudah terpasang?
/opt/hermes-agent/bin/hermes kanban boards          # papan yang ada
/opt/hermes-agent/bin/hermes kanban stats           # jumlah per status
/opt/hermes-agent/bin/hermes kanban list
```

`kanban` adalah subcommand bawaan Hermes — SQLite-backed, dipakai bersama semua profile. Kalau ada, tidak ada alasan memasang aplikasi kanban terpisah.

---

## Skema DB yang perlu diketahui

`~/.hermes/kanban.db`, tabel `tasks`. Kolom untuk rendering board:

```
id, title, body, assignee, status, priority, created_at, completed_at,
created_by
```

Status yang sah: `triage`, `todo`, `scheduled`, `ready`, `running`, `blocked`, `done`. Urutan kolom board yang enak dibaca: `triage · todo · ready · running · blocked · scheduled · done`.

Cek ulang dengan `PRAGMA table_info(tasks)` sebelum menulis — jangan andalkan daftar ini kalau versi Hermes berubah:

```python
import sqlite3
c = sqlite3.connect("/root/.hermes/kanban.db")
for r in c.execute("PRAGMA table_info(tasks)"):
    print(r[1], r[2])
```

---

## Pola yang dipakai

Satu file `kanban_board.py` dengan dua mode:

- **statis** — `python3 kanban_board.py` → tulis `kanban-board.html` dengan data tertanam. Bisa dikirim ke user dan dibuka langsung di browser HP. Drag jalan secara visual, ada label "mode baca-saja" karena `fetch` gagal tanpa server.
- **serve** — `python3 kanban_board.py --serve` → `http.server` di `:8765`, dengan `GET /api/tasks` dan `POST /api/{pindah,tambah,hapus}`.

Kuncinya: **satu source of truth**. Board membaca dan menulis `kanban.db` yang sama dengan CLI. Jangan bikin toko data kedua — itu sumber konflik yang tidak perlu.

### Tiga endpoint tulis

```python
con = sqlite3.connect(str(DB))

# pindah
cur = con.execute("UPDATE tasks SET status=? WHERE id=?", (status, tid))

# tambah
tid = "t_" + uuid.uuid4().hex[:8]
con.execute("INSERT INTO tasks (id, title, status, priority, created_at, created_by)"
            " VALUES (?,?,?,?,?,?)", (tid, judul, status, 0, int(time.time()), "board"))

# hapus
cur = con.execute("DELETE FROM tasks WHERE id=?", (tid,))

con.commit()
ok = cur.rowcount > 0
```

Validasi `status` terhadap daftar kolom yang sah **sebelum** UPDATE/INSERT. Tanpa itu, salah ketik di JS mengubah DB jadi sampah yang tidak bisa dirender.

Satu handler `do_POST` yang bercabang pada `self.path` lebih pendek daripada tiga handler terpisah — dan ingat `con.close()` di **kedua** jalur (sukses dan 404), kalau tidak koneksi bocor di tiap request nyasar.

### Kerangka HTML

- `<section class="kolom" data-status="...">` per kolom, `<div class="drop" id="kol-<status>">` sebagai zona lepas.
- Kartu: `el.draggable = true`, `dragstart` menyimpan objek tugas di variabel modul, `dragover` → `preventDefault()` + highlight, `drop` → ubah `status` di memori, gambar ulang, lalu POST.
- `dragend` wajib membersihkan class highlight — kalau tidak, kolom tetap menyala setelah drag gagal.
- Tombol hapus pakai `e.stopPropagation()` supaya klik tidak ikut memicu drag/klik kartu.

**Pitfall:** tanpa `e.preventDefault()` di `dragover`, `drop` tidak pernah terpicu. Ini penyebab paling umum drag & drop "tidak jalan" di HTML5 native.

**Pitfall:** kartu yang di-`innerHTML` ulang kehilangan listener. Pasang listener setelah membuat elemen (`document.createElement`), bukan lewat `onclick` di string HTML.

**Pitfall:** satu fungsi `kirim(id, status)` yang meng-hardcode `/api/pindah` harus digeneralisasi jadi `kirim(url, payload)` begitu endpoint kedua muncul. Jangan salin-tempel `fetch` per endpoint.

---

## Tema visual: meniru aplikasi lain yang sudah ada di mesin

Kalau user bilang **"seperti tampilan <app>"** dan app itu jalan di localhost, **baca CSS aslinya, jangan menebak palet.** Teardown Next.js/Tailwind:

```bash
curl -sL http://127.0.0.1:<port> -o /tmp/a.html
grep -o -E '<title>[^<]*</title>|href="[^"]*\.css"' /tmp/a.html
curl -s http://127.0.0.1:<port>/_next/static/css/<hash>.css -o /tmp/a.css

# token tema aslinya
grep -o -E '\-\-color-(bg|bg-alt|surface|border|text-main|text-muted|brand-[0-9]+|primary)[^;]*;' /tmp/a.css | sort -u
# hex paling sering dipakai, kalau variabelnya tidak lengkap
grep -o -E '#[0-9a-fA-F]{6}' /tmp/a.css | sort | uniq -c | sort -rn | head -18
# font & shadow
grep -o -E "font-family:[^;}]*" /tmp/a.css | sort -u | head -5
grep -o -E '\-\-shadow-[a-z-]+:[^;]*;' /tmp/a.css | head -3
```

Hasil yang benar-benar dipakai (9Router, suatu dashboard AI-infra): bg terang `#fdfaf6`→`#f7f3ee` gradasi, bg gelap `#1a1a1a`→`#1f1f1e`, brand `#e56a4a`/`#ea7855`/`#ee8d6a`, aksen `#f97815`, border `#e5e7eb`/`#333`, font Inter, shadow `0 2px 12px -2px #e56a4a2e`.

Cara memakainya: definisikan semuanya sebagai CSS variable di `:root`, lalu **duplikat blok itu di `@media (prefers-color-scheme: dark)`**. Satu board, dua tema, tanpa toggle JS. Elemen yang menandakan "ini aplikasi lain" biasanya bukan warna saja — header sticky + `backdrop-filter: blur()`, dot brand dengan halo, badge count berbentuk pill, kartu `border-radius: 11px` dengan hover lift + shadow hangat, scrollbar bertinta brand.

---

## Verifikasi — jangan cuma lihat HTTP 200

```bash
curl -s -o /dev/null -w "%{http_code}\n" http://127.0.0.1:8765/
curl -s http://127.0.0.1:8765/api/tasks | python3 -c "import json,sys; print(len(json.load(sys.stdin)))"

# bukti tiap endpoint benar-benar menulis:
curl -s -X POST -H "Content-Type: application/json" \
     -d '{"id":"t_xxx","status":"done"}'  http://127.0.0.1:8765/api/pindah
curl -s -X POST -H "Content-Type: application/json" \
     -d '{"title":"Tes","status":"todo"}' http://127.0.0.1:8765/api/tambah
curl -s -X POST -H "Content-Type: application/json" \
     -d '{"id":"t_yyy"}'                   http://127.0.0.1:8765/api/hapus
/opt/hermes-agent/bin/hermes kanban list
```

Baris terakhir itu yang menentukan. Kalau `hermes kanban list` menunjukkan perubahan, board benar-benar terhubung. Tampilan yang berubah saja bukan bukti.

**Pitfall verifikasi:** setelah `POST /api/tambah` dibalas `{"ok":true,"id":"t_..."}`, hapus lagi tugas uji itu. Kalau tidak, papan user terisi sampah.

---

## Screenshot board (kalau user minta lihat hasilnya)

Tidak ada browser headless di proot secara default. Jalan yang teruji: Playwright + Chromium, ke venv yang sudah ada.

```bash
/root/.venv-pdf/bin/pip install playwright
/root/.venv-pdf/bin/playwright install chromium
apt-get install -y -q libatk1.0-0 libatk-bridge2.0-0 libcups2 libdrm2 \
  libxkbcommon0 libxcomposite1 libxdamage1 libxfixes3 libxrandr2 libgbm1 \
  libpango-1.0-0 libcairo2 libasound2 libnss3 libnspr4
```

Chromium gagal start dengan `error while loading shared libraries: libatk-1.0.so.0` — itu daftar apt di atas yang kurang, bukan masalah Playwright.

```python
from playwright.sync_api import sync_playwright
with sync_playwright() as p:
    b = p.chromium.launch(args=["--no-sandbox", "--disable-gpu"])
    for tema in ("light", "dark"):
        pg = b.new_page(viewport={"width": 2200, "height": 760},
                        device_scale_factor=2, color_scheme=tema)
        pg.goto("http://127.0.0.1:8765/", wait_until="networkidle", timeout=40000)
        pg.wait_for_timeout(2200)          # beri waktu @import font selesai
        pg.screenshot(path=f"/root/kanban-shot-{tema}.png")
    b.close()
```

`color_scheme=` di `new_page` adalah cara termurah memotret dua tema sekaligus dari satu board.

**Pitfall lebar viewport:** board 7 kolom butuh ~2200 px. Di 1720 px kolom terakhir (`done`) keluar layar, dan model vision yang memeriksa screenshot akan melaporkan "counter bilang 4 tugas tapi kartu cuma 3 — bug hitung". Itu **bukan** bug, cuma scroll horizontal. Cek jumlah sebenarnya lewat DOM sebelum mempercayai vision:

```python
pg.evaluate("document.querySelectorAll('.kolom').length")
pg.evaluate("document.querySelectorAll('.kartu').length")
```

Atau pakai `full_page=True` supaya semua kolom ikut terpotret.

---

## Kenapa tidak pakai project-management open source

Kalau user minta alternatif, ini yang benar-benar dibandingkan:

| Project | Bahasa | Berat |
|---|---|---|
| **Vikunja** (`go-vikunja/vikunja`) | Go | 1 binary ~43 MB, SQLite built-in — paling ringan |
| Kanboard (`kanboard/kanboard`) | PHP | butuh PHP-FPM |
| Planka (`plankanban/planka`) | JS | butuh Node + Postgres |
| Wekan (`wekan/wekan`) | Meteor | 670 MB, butuh MongoDB |
| Plane (`makeplane/plane`) | TS | butuh Postgres + Redis |
| Kan (`kanbn/kan`) | Next.js | Postgres + pnpm, clone Trello |

Semua butuh database server atau runtime yang belum tentu ada. Board sendiri menang karena **nol dependensi dan menulis ke DB yang sudah dipakai CLI**.

Kalau user tetap mau aplikasi penuh, **Vikunja** pilihannya: satu binary, SQLite, tidak butuh Docker maupun Node. Ambil dari `https://github.com/go-vikunja/vikunja/releases` → `vikunja-v<ver>-linux-arm64-full.zip`. Cek jumlah bintang/ukuran repo sebelum menawarkan yang lain:

```bash
curl -s "https://api.github.com/repos/<owner>/<repo>" -o /tmp/r.json
python3 -c "import json;d=json.load(open('/tmp/r.json'));print(d.get('full_name'),d.get('language'),d.get('stargazers_count'))"
```

**Docker tidak tersedia di proot Android/Termux** — jangan tawarkan `docker compose up` sebagai jalan utama. Itu memaksa user menempuh jalur yang tidak akan pernah jalan.

**Pitfall:** kalau user bilang "pake sulit aja" / "yang gampang", berhenti menawarkan opsi berat. Kembali ke board stdlib yang sudah jalan. Jangan mengulang unduhan binary 43 MB sebagai jawaban.

---

## Batasan yang harus disebutkan saat serah terima

- Tidak ada auth — siapa pun yang bisa menjangkau `:8765` bisa memindah kartu. Aman hanya di jaringan lokal.
- Perubahan status ditulis langsung; tidak ada undo. `hermes kanban` CLI tetap jalur resmi untuk operasi berat (assign, dispatch, archive).
- Kolom `archived` tidak ditampilkan.

Sebutkan ini sebelum user menemukannya sendiri.

---

## Hubungan dengan dashboard Hermes

`hermes dashboard` adalah web UI resmi, tapi **menolak bind non-loopback tanpa auth**:

```
Refusing to bind dashboard to 0.0.0.0 — the auth gate engages on non-loopback binds,
but no auth providers are registered.
```

Artinya membuka dashboard dari HP butuh salah satu: password di `dashboard.basic_auth` (config.yaml), tunnel (SSH/Tailscale), atau plugin auth. Jangan tawarkan `--host 0.0.0.0` sebagai solusi — perintahnya akan langsung mati.

**Pitfall:** `hermes dashboard --stop` mengirim sinyal yang ikut mematikan shell pemanggil (`exit -15`). Cek state setelahnya dengan `hermes dashboard --status`, dan jangan menganggap exit code non-zero sebagai kegagalan perintah.

**Pitfall:** `ss` dan `netstat` biasanya tidak ada di proot. Jangan pakai untuk cek port — pakai `curl -s -o /dev/null -w "%{http_code}"` langsung ke portnya.

**Pitfall:** `hermes dashboard --status` bisa melaporkan proses `bash -lic` sebagai "dashboard process" — itu shell pembungkus yang masih hidup, bukan server. Verifikasi dengan `curl` ke portnya, bukan dengan daftar PID.

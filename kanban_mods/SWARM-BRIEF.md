# SWARM-BRIEF — Panel '🐝 Swarm' (Mission Control) di Board :8081

> Eksekutor: swarm-dash. Target: /root/kanban_board_dalang.py (1-file, Python f-string).
> Pola referensi: SwarmOps di /tmp/aod (Next.js) — KECUALI data MOCK: semua data panel ini ASLI dari file/DB/gateway. JANGAN install Next.js.
> Board udah: SO_REUSEADDR, auto-respawn via /root/kanban_auto.sh (.bashrc), git repo di /root.

---

## 1. TUJUAN
Tambah 1 tab baru `🐝 Swarm` (`data-proj="swarm"`) di grup tab "Sistem". Layout = pola SwarmOps mission-control:
- Strip KPI atas (4 card: provider sehat, cron aktif, gateway live, video next)
- 4 sub-panel grid: Agent Map / Live Metrics / Message Stream / Active Tasks
Semua data dari sumber asli (path di §2). Refresh 30 detik saat tab aktif (pola sama dgn muatVideo).

## 2. MAPPING DATA ASLI → PANEL

### KPI strip atas
| KPI | Sumber | Hitung |
|---|---|---|
| Provider sehat X/Y | /root/kanban_mods/provider_health_report.json → `summary` | `healthy`/`total` (sekarang 5/10; degraded di report = "not healthy") |
| Cron aktif N | /root/.hermes/profiles/xendeep/cron/jobs.json → `jobs[]` | count `enabled==true` (dict: 18 job, field: id/name/schedule{kind,expr,display}/schedule_display/enabled/script/no_agent) |
| Gateway live? | http://localhost:20128 — probe `GET /v1/models` (401 = live, timeout/conn-error = down; `urlopen` timeout 3s, tangkap semua) | "LIVE :20128" / "DOWN" |
| Video next HH:MM | /root/novel/state/video/schedule.json → `rotasi.next` (ISO 8601) | `datetime.fromisoformat(...).strftime("%H:%M")` — PUNYA helper `_video_next_hhmm()` di L360, REUSE (panggil langsung) |

### (b) Agent Map — topology sederhana
Nodes: 1 gateway (center) + 18 cron jobs + 5 tim novel + 10 provider = ~34 node.
Render: grid CSS (bukan SVG wajib) — kolom per-kategori, 1 chip/node per item:
- Gateway: `OmniRoute :20128` (status live/down dari probe §2)
- Cron (jenis `worker`): dari jobs.json → `name` + `schedule_display` (atau `schedule.display`) + badge ON/OFF (`enabled`)
- Tim novel (jenis `agent`): statis `["Bao","Yan","Tutu","Sage","Alkemis"]` (label "tim novel/kritikus"), status `active`
- Provider (jenis `router`): dari provider_health_report → nama + `status` (healthy=green/degraded=amber)
Posisi: grid auto (CSS `grid-template-columns:repeat(auto-fill,minmax(150px,1fr))`) — gak perlu coordinate abs.

### (c) Live Metrics
Per provider (dari provider_health_report.json `providers` dict):
- bar `health_score` (width % warna: ≥90 hijau, 60-89 amber, <60 merah)
- `error_rate_24h` (%) + `last_success_ms` (latency) + `total_calls_24h`
Urut: health_score ascending (paling buruk di atas).

### (d) Message Stream
Ticker: heartbeat = `task_events` DB (SELECT task_id, event, created_at ... ORDER BY created_at DESC LIMIT 12, join tasks ambil title) + `last_heartbeat_at` per task running + timestamp provider health report (`generated_at`). Format 1 baris/item: `HH:MM:SS  [src] text`. Kalau task_events kosong → fallback: baris dari riwayat video (`riwayat[]`: tanggal, tg_sent) + generated_at provider health. Ini data ASLI, bukan mock.

### (e) Active Tasks
Dari DB kanban (pola `baca()` L48): task `status IN ('running','review','blocked','scheduled')` → {id,title,assignee,status,last_heartbeat_at}. Tampilkan max 8, badge status + lama heartbeat (`xx mnt lalu`).

## 3. SPEC endpoint /api/swarm (1 fetch, server-side agregasi)
```
GET /api/swarm → 200 JSON:
{
  "kpi": {"providers_healthy": 5, "providers_total": 10,
          "cron_active": 14, "cron_total": 18,
          "gateway_live": true, "gateway_port": 20128,
          "video_next": "07:00"},
  "agents": [
    {"id":"gw","name":"OmniRoute :20128","type":"gateway","status":"live"},
    {"id":"cron-<id>","name":"gateway-watchdog","type":"worker","status":"on","sched":"every 3m"},
    {"id":"team-bao","name":"Bao","type":"agent","status":"active","role":"tim novel"},
    {"id":"prov-aihorde","name":"aihorde","type":"router","status":"healthy"}
  ],
  "providers": [
    {"name":"aihorde","score":100.0,"status":"healthy",
     "err_rate":0.0,"last_ms":8,"calls":50}
  ],
  "stream": [{"ts":"12:48","src":"task_events","text":"..."}],
  "active_tasks": [{"id":"...","title":"...","assignee":"...","status":"running","heartbeat_age_s":120}],
  "video_next": "07:00",
  "video_render": "idle",
  "ts": 1765690800
}
```
TOLERANSI: file report hilang / DB error / gateway mati → JANGAN 500. Kembalikan struktur sama dengan field default (provider: [], gateway_live:false, stream:[]) + `"warn": "reason"` (pola `parse_json_safe` + try/except, seperti `baca_video_schedule`).

## 4. LANGKAH EKSEKUSI (anchor = baris kini, total 2693)

1. **Helper `def baca_swarm():`** — taruh setalah `baca_info_header()` (berakhir L471, sebelum `baca_monitoring` L476). Body:
   - `import json, sqlite3, time, urllib.request` (local import, pola L492)
   - `DB` sudah global (L48). `parse_json_safe` sudah diimport L27.
   - Baca 3 file + probe gateway (urlopen 3s timeout) + query task_events/task running.
   - REUSE `_video_next_hhmm()` & `_video_render_status()` (L360/L379) utk video_next.
   - >40 baris body → tulis ke `/tmp/new_fn.py` lalu line-range replace (script python), JANGAN patch tool (truncation pitfall).
2. **Endpoint do_GET** — di block L2285 (`elif path == "/api/info-header":`) sisipkan:
   `elif path == "/api/swarm": self._json(baca_swarm())`
3. **Tab button** — grup "Sistem" (L1413-1419), setelah tombol video (L1419):
   `<button class="tab swarm" data-proj="swarm">🐝 Swarm</button>`
4. **View div** — setelah L1448 (`<div id="view-video" ...>`):
   `<div id="view-swarm" style="display:none"></div>`
5. **CSS `#view-swarm`** — blok baru setelah `#view-video .hint` (L1260), sebelum `@media` L1261. Class: `.swm-wrap`(max-width 1200, margin auto), `.swm-kpi`(grid 4col, card pola `.stat-card` L2099), `.swm-grid`(grid 2x2 sub-panel, `grid-template-columns:repeat(auto-fit,minmax(340px,1fr))`), `.swm-panel`(var(--surface) border radius 12, p-4), `.swm-map`(grid auto-fill minmax(150px,1fr) gap 8), `.swm-node`(chip border-left 3px per type), `.swm-bar`(track 8px + fill width %), `.swm-stream`(max-height 260px overflow auto, font-mono 11px), `.swm-table`. Warna status pake var(--brand)/ok/warn/err yg ada di CSS board. Semua di dalam f-string render() → brace JS/CSS gak relevan (CSS normal), tapi JANGAN ada `{` Python-fstring di CSS (pake `{{ }}` cuma untuk JS; CSS blok `{{ }}` pun karena seluruh string HTML satu f-string L1051 — YEP, seluruh render() adalah f-string: semua `{` CSS/JS harus `{{`).
6. **JS** — setelah blok muatVideo (L2165, sebelum `renderVideoPanel` or setelah L2172), tambah (semua brace `{{ }}` karena f-string):
   ```
   let SWM = {}; let swmInterval = null;
   async function muatSwarm() { fetch('/api/swarm') → SWM = json → renderSwarm(); catch → '#view-swarm' innerHTML '.kosong' pesan }
   function startSwarmRefresh() { stopSwarmRefresh(); muatSwarm(); swmInterval=setInterval(muatSwarm,30000); }
   function stopSwarmRefresh() { clearInterval; null }
   function renderSwarm() { bangun #view-swarm: KPI 4 card + .swm-grid 4 panel (map/metrics/stream/tasks) dari SWM. esc() utk semua text. }
   ```
7. **`terapkanView()` (L1662-1679) — UPDATE SEMUA bagian:**
   - L1663 `views`: tambah `'swarm':['swarm']`
   - L1665 `all`: tambah `'swarm'`
   - L1670 baris stop: tambah `stopSwarmRefresh();`
   - L1671-1678 branches: tambah `else if (projAktif === 'swarm') startSwarmRefresh();`
8. **Git commit** (`git add -f kanban_board_dalang.py`) setelah verify — repo /root, file ini sering untracked → `-f` wajib.

## 5. VERIFY CHECKLIST (semua HARUS lolos sebelum klaim selesai)
```
# 1. Python compile
python3 -c "compile(open('/root/kanban_board_dalang.py').read(),'x','exec')"
# 2. Restart AMAN (skill kanban-server-restart):
#    kill loop /proc cmdline match "python3 /root/kanban_board_dalang.py --serve" (JANGAN pkill -f umum)
#    sleep 3; curl -s -o /dev/null -w "%{http_code}" http://localhost:8081/   # expect 000
#    launch: terminal(background=true) python3 /root/kanban_board_dalang.py --serve
#    (atau biarkan kanban_auto.sh auto-respawn saat shell baru — file di disk udah baruan)
# 3. Endpoint baru hidup (404 = instance LAMA belum restart!):
curl -s http://localhost:8081/api/swarm | python3 -m json.tool | head -30
#    → 200, kpi.providers_healthy≈5, agents≥30, providers=10
# 4. HTML markers:
curl -s http://localhost:8081/ | grep -c "view-swarm"      # ≥2 (div + JS)
curl -s http://localhost:8081/ | grep -c "swarm"            # tab + branch
# 5. JS syntax (ekstrak isi <script> ke file temp + node --check):
curl -s http://localhost:8081/ | python3 -c "import sys,re; h=sys.stdin.read(); m=re.findall(r'<script>(.*?)</script>',h,re.S); open('/tmp/swarm_js.js','w').write('\n'.join(m))"
node --check /tmp/swarm_js.js   # (jika node ada; skip + cat error kalau tidak ada node)
```

## 6. PITFALLS (yang udah ketahuan)
- **f-string brace**: SELURUH HTML = 1 f-string (L1051). JS `{{ }}` wajib; CSS `{ }` biasa karena CSS di dalam f-string juga harus `{{ }}` (cek blok `#view-video` L1238 — CSS pake `{{ }}` di sana → ikuti). 1 brace bolong = SyntaxError pas render, server gak start.
- **terapkanView**: 3 tempat harus ke-update (views dict + all list + stop line + branch baru) — lupa `all` → view-swarm gak pernah di-hide saat pindah tab; lupa stop line → double refresh saat tab di-quit.
- **Patch tool >40 baris truncates** body function — pake `/tmp/new_fn.py` + line-range replace script (pola skill kanban-server-restart "Patch tool truncation").
- **Restart**: JANGAN `pkill -f kanban_board_dalang` (nembak Hermes bash sendiri). Pakai loop /proc cmdline match. `Address already in use` setelah kill = TIME_WAIT, SO_REUSEADDR udah di-set → tunggu 3-5s + curl probe 000, cek /tmp/kanban_server.log.
- **Path sumber data**: jobs.json di profile **xendeep** (`/root/.hermes/profiles/xendeep/cron/jobs.json`), provider report di `/root/kanban_mods/`, video di `/root/novel/state/video/`. Jangan nebak path lain.
- **task status di DB = 'running'** (bukan 'in_progress' — mapping JS L1579: kolom in_progress ↔ status 'running'). Query Active Tasks: `status IN ('running','review','blocked','scheduled')`.
- **task_events mungkin kosong** → fallback stream (§2d), jangan 500.
- **provider report bisa stale** (di-generate cron provider-health-scan 6h) → tampilkan `generated_at` di panel Live Metrics biar jelas.
- **esc()** semua text dari DB/file sebelum innerHTML (pola ada di board).
- Jangan ganggu `/mods/*.js` (provmgmt/ptb/control/schedule = modul terpisah, swarm inline di main script karena kecil + 1 endpoint).

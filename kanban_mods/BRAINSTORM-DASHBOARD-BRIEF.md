# BRIEF: Brainstorm Dashboard Modular
**To:** Rezer (one-shot builder)
**From:** Xendeep (orchestrator)
**Date:** 2026-12-13
**Priority:** HIGH

## Konteks
Kita mau dashboard modular yang ngambil konsep dari 5 sumber riset:
1. HUMAN AgenticTrust (KPI strip, agent list, trust score, filters)
2. Gander (live floor, needs-you rail, cost per session, task queue)
3. Paperclip (4 pilar, heartbeat, budget/cost, design token, org chart)
4. Founder-skills (brainstorm pipeline: ide → validate → scope → plan → review → memory)
5. Token management (breakdown per model, budget, exhaustion, error rate)

Dashboard ini untuk **ekosistem internal** (8 profil, 18 cron, 10-13 provider, OMR :20128, Hermes).

## Deliverable
**1 file:** `/root/kanban_mods/brainstorm_dashboard.html`
- Single-file HTML + CSS + JS (no external deps)
- Dark theme
- Responsive (mobile-first)
- Data dari 2 sumber:
  - `http://localhost:8081/api/swarm` (live: kpi, agents, providers, active_tasks, video_render)
  - Static JSON files di `/root/kanban_mods/` (provider_quota_state_report.json, quota_router_report.json, exhaustion_predictor_report.json, IDE-PLAN.json, cron/jobs.json)

## 7 Modul (masing-masing = object JS dengan `render()` + `data()` method)

### M1: KPI Strip (atas, ala HUMAN + Gander)
- Total providers / healthy / degraded / exhausted
- Total calls 24h, error rate %
- Total tokens 24h
- Cron active / total
- Gateway status (live/stopped + port)
- Token budget: used vs limit per provider (ring chart atau bar)

### M2: Provider/Model List (ala HUMAN AI Agents List)
- Table: provider, model, status, trust (H/M/L based on error_rate), calls_24h, tokens_24h, error_rate, avg_latency
- Data: `/root/kanban_mods/provider_quota_state_report.json` (entries[], 85 baris)
- Trust logic: error_rate < 0.05 = H, < 0.15 = M, else L
- Filter: by provider, by status, by model
- Click row → M3 detail

### M3: Token Management / Cost Dashboard (ini yang user minta khusus)
- **Breakdown per model:** bar chart tokens per model (dari provider_quota_state_report.json)
- **Budget per provider:** remaining_pct + predicted_exhausted_at (dari exhaustion_predictor_report.json)
- **Exhaustion warning:** highlight provider yang is_exhausted=true atau predicted_exhausted_at < 2h
- **Error rate per model:** badge merah kalau > 0.1
- **Route score:** dari quota_router_report.json (route_score, rank, backoff_level)
- **Summary:** total_providers, routable, exhausted, inactive, primary_recommendation

### M4: Brainstorm Pipeline (konsep founder-skills)
- IDE-PLAN visual: 5 kolom (discovered → active → planned → implemented → rejected/parked)
- Data: `/root/kanban_mods/IDE-PLAN.json`
- Tiap kartu: id, title, impact (high/medium/low), effort, status
- Filter: by impact, by status
- Bisa tambah ide baru (form: title, description, impact, effort) → simpen ke localStorage + note di console
- Progress: bar chart % per status

### M5: Cron/Routines (ala Paperclip Routines)
- Table: 18 cron jobs dari `/root/.hermes/profiles/xendeep/cron/jobs.json`
- Kolom: name, model, provider, skills, status (active/paused), last_run
- Data: jobs.json (keys: id, name, prompt, skills, model, provider, etc.)
- Filter: by provider, by status
- KPI: active vs paused count

### M6: Org Chart / Team (ala Paperclip)
- 8 profil asisten: xendeep, tike, zork, kurasi, swarm-dash, riset, rezer, novel
- Tiap profil: nama, model, status, last_activity
- Data: dari `/api/swarm` agents[] (type=profile)
- Visual: simple tree atau grid cards

### M7: Activity / Events Log
- Recent activity dari `/api/swarm` stream[]
- Error log dari provider_quota_state_report.json (entries with err > 0)
- State changes (exhaustion, pre_warm)
- Filter: by severity, by provider

## Arsitektur Modular
```javascript
// Tiap modul = object:
const M1_KPI = {
  id: 'kpi-strip',
  render(container) { /* DOM */ },
  data() { /* fetch + transform */ },
};
const M2_PROVIDERS = { /* same pattern */ };
// ... M3-M7

// Dashboard controller:
const modules = [M1_KPI, M2_PROVIDERS, M3_TOKENS, M4_PIPELINE, M5_CRON, M6_ORG, M7_ACTIVITY];
// render semua, atau subset. Gampang tambah/kurang: tambah object ke array.
```

## Design Token (acuan Paperclip DESIGN.md)
- 1 CSS file inline, semua warna dari `:root` custom properties
- Status badge: 1 set (live=green, degraded=yellow, exhausted=red, running=blue, paused=gray, awaiting=orange)
- Machine values (ID, cost, token, timestamp): monospace font
- Hierarchy by position/weight, bukan borders
- Density dari info, bukan chrome
- 1 nama per konsep (task, bukan issue/ticket)

## Data Mapping (VERIFIED)
| File | Shape | Keys |
|------|-------|------|
| `/root/kanban_mods/provider_quota_state_report.json` | dict | generated_at, window_hours, upserted, entries[] |
| `entries[]` | list (85) | provider, model, connection_id, calls_24h, ok, err, error_rate, tokens_total_24h |
| `/root/kanban_mods/quota_router_report.json` | dict | generated_at, providers[], summary |
| `providers[]` | list (13) | provider, active, route_score, status, quota_remaining_pct, quota_exhausted, quota_reset_at, error_rate_24h, calls_24h, backoff_level, avg_latency_ms, rank |
| `summary` | dict | total_providers, routable, exhausted, avoid, inactive, primary_recommendation |
| `/root/kanban_mods/exhaustion_predictor_report.json` | dict | generated_at, providers[], summary |
| `providers[]` | list (13) | provider, tokens_used_24h, usage_rate_per_hour, remaining_pct, is_exhausted, next_reset_at, predicted_exhausted_at, pre_warm, basis |
| `summary` | dict | total, exhausted, pre_warm_required[], now |
| `/root/kanban_mods/IDE-PLAN.json` | dict | generated_at, purpose, summary, discovered[], active[], planned[], parked[], implemented[], rejected[], protocol |
| `discovered[]` | list (10) | id, title, url, notes |
| `active[]` | list (12) | title, description, impact, effort |
| `planned[]` | list (4) | id, title, description, impact, effort |
| `implemented[]` | list (6) | title, implemented_at, note |
| `/root/.hermes/profiles/xendeep/cron/jobs.json` | dict | jobs[] |
| `jobs[]` | list (18) | id, name, prompt, skills, skill, model, provider, provider_snapshot, model_snapshot, base_url, script, no_agent, context_from, schedule, schedule_display, repeat, enabled, state, paused_at, paused_reason, created_at, next_run_at, last_run_at, last_status, last_error, last_delivery_error, deliver, origin, enabled_toolsets, workdir, fire_claim |
| `http://localhost:8081/api/swarm` | dict | kpi{}, agents[], providers[], stream[], active_tasks[], video_render{}, ts, provider_generated_at |
| `kpi` | dict | providers_healthy, providers_total, cron_active, cron_total, gateway_live, gateway_port, video_next |
| `agents[]` | list | id, name, type, status, ... |
| `stream[]` | list | event data |

## Acceptance Criteria
1. File `/root/kanban_mods/brainstorm_dashboard.html` ada + bisa dibuka di browser
2. 7 modul render (KPI, Provider List, Token Mgmt, Pipeline, Cron, Org, Activity)
3. Data dari /api/swarm + 5 static JSON files (fetch cross-origin: pake `<script>` inline atau proxy)
4. Design: dark theme, status badge konsisten, machine values monospace
5. Modular: tambah/kurang modul = tambah/kurang object di array
6. Filter berfungsi (per modul)
7. Token breakdown per model visible (bar chart)
8. Exhaustion warning visible
9. IDE-PLAN pipeline visual
10. Responsive (mobile)

## Pitfall
- **CORS**: static JSON di file system gak bisa di-fetch dari browser. Solusi: embed data inline di HTML (bikin Python script generator), ATAU serve via board :8081 (tambah endpoint). **Pilihan: embed data inline** (bikin `/root/kanban_mods/gen_brainstorm_dashboard.py` yang generate HTML + data inline).
- **Data stale**: exhaustion_predictor_report.json generated 2026-12-11 (2 hari). OK, tetap pake + note "data as of".
- **jobs.json**: cek struktur beneran (mungkin nested di `jobs` key).
- **/api/swarm**: pake `fetch('http://localhost:8081/api/swarm')` — butuh same-origin atau CORS. Kalau standalone file, pake `file://` → fetch gak bisa. Solusi: serve via board :8081 (tambah `/brainstorm_dashboard.html` endpoint).

**FINAL APPROACH:**
- Bikin `/root/kanban_mods/gen_brainstorm_dashboard.py` — generate HTML dengan data inline (embed JSON + fetch /api/swarm relative)
- HTML di-serve via board :8081: tambah endpoint `/brainstorm` di kanban_board_dalang.py
- Atau: pake Python http.server simple di port 8090 yang serve HTML + data

**Paling simple & robust:**
1. `/root/kanban_mods/brainstorm_dashboard.html` — HTML + CSS + JS, data fetch dari `http://localhost:8081/api/swarm` + embed JSON inline (di-generate)
2. `/root/kanban_mods/gen_brainstorm_dashboard.py` — generate HTML + embed JSON data
3. `/root/kanban_mods/brainstorm_dashboard_server.py` — Python http.server di port 8090, serve HTML + proxy JSON

## Commit Spec
```bash
cd /root
git add -f kanban_mods/brainstorm_dashboard.html kanban_mods/gen_brainstorm_dashboard.py kanban_mods/brainstorm_dashboard_server.py
git commit -m "brainstorm-dashboard: 7 modul (KPI, providers, tokens, pipeline, cron, org, activity) + data embed + server :8090"
```

## Verify
```bash
python3 -m py_compile /root/kanban_mods/gen_brainstorm_dashboard.py
python3 -m py_compile /root/kanban_mods/brainstorm_dashboard_server.py
python3 /root/kanban_mods/gen_brainstorm_dashboard.py  # generate HTML
# cek HTML ada:
ls -la /root/kanban_mods/brainstorm_dashboard.html
# server jalan:
python3 /root/kanban_mods/brainstorm_dashboard_server.py &
curl -s http://localhost:8090/ | head -20
```

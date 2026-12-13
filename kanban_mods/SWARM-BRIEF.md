# BRIEF: Panel Swarm / Mission Control di board :8081

> Eksekutor: **swarm-dash** · Xendeep = manager. Data source SEMUA ter-verify 2026-12-13.
> Pola: SwarmOps (KPI-atas + sub-panel), tapi DATA ASLI kita (bukan mock).

## 1. TUJUAN
Tab baru `🐝 Swarm` (data-proj=`swarm`) di board `kanban_board_dalang.py` :8081.
1 panel = KPI strip atas + 4 sub-panel. Server-side agregasi 1 fetch ringan.

## 2. DATA ASLI (verified, path + bentuk)
- **Provider** `/root/kanban_mods/provider_health_report.json` → `providers` (10) + `summary`
  `{total:10, healthy:5, degraded:5, error:0, unknown:0}`. Per provider:
  `status`(healthy/degraded), `health_score`(float), `error_rate_24h`, `last_success_ms`.
  Contoh: aihorde healthy 100.0 err0.0 lat8ms · cohere degraded 78.2 err0.4368.
- **Cron** `/root/.hermes/profiles/xendeep/cron/jobs.json` → 18 job. Field
  `name`,`schedule.display`(mis. "every 3m"),`no_agent`(bool). Contoh gateway-watchdog
  every 3m, provider-quota-fill every 30m, novel-dewan 0 9 * * * (agent).
- **Video** `/root/novel/state/video/schedule.json` → `rotasi.next`(ISO "2026-12-13T07:00"),
  `riwayat` (len 2), `render.status`.
- **Gateway** `http://localhost:20128/` → live=307 (HTTP ok = up; bukan 000).
- **Active tasks** endpoint `/api/tasks` (udah ada) → list 52, keys
  `id,title,assignee,status,priority`; `running`+`ready`=24. Filter di client
  `status in ['running','ready','scheduled']`.

## 3. MAPPING (apa -> panel)
| Sub-panel | Source |
|---|---|
| KPI strip atas | provider sehat X/Y (summary), cron aktif N (jobs), gateway live?, video next HH:MM |
| Agent Map | node: cron jobs + 5 tim novel (Bao/Yan/Tutu/Sage/Alkemis) + gateway + video pipeline. SVG/HTML grid, link sederhana |
| Live Metrics | per provider: bar health_score + error_rate_24h + last_success_ms |
| Message Stream | cron output terbaru (jobs no_agent yang last_success) — fallback ticker heartbeat /root/.hermes/profiles/xendeep/cron/ticker_heartbeat |
| Active Tasks | /api/tasks filter running/ready/scheduled (judul + assignee + status) |

## 4. SPEC endpoint /api/swarm (server-side agregasi, 1 fetch)
```python
def baca_swarm():
    import json, time
    out = {"kpi": {}, "agents": [], "providers": [], "stream": [], "active_tasks": [],
           "video_next": None, "gateway": False, "ts": int(time.time())}
    # provider (dari report json)
    try:
        ph = json.load(open("/root/kanban_mods/provider_health_report.json"))
        out["kpi"]["provider"] = ph.get("summary", {})
        out["providers"] = [
            {"name": k, "score": v.get("health_score"), "status": v.get("status"),
             "err24h": v.get("error_rate_24h"), "lat": v.get("last_success_ms")}
            for k, v in ph.get("providers", {}).items()]
    except Exception: pass
    # cron
    try:
        j = json.load(open("/root/.hermes/profiles/xendeep/cron/jobs.json"))
        jobs = j.get("jobs", j) if isinstance(j, dict) else j
        out["kpi"]["cron"] = {"total": len(jobs), "agent": sum(1 for x in jobs if not x.get("no_agent"))}
        out["agents"] = [{"id": x.get("id"), "name": x.get("name"), "type": "cron",
                          "sched": (x.get("schedule") or {}).get("display"),
                          "agent": not x.get("no_agent")} for x in jobs]
    except Exception: pass
    # video + gateway
    try:
        out["video_next"] = json.load(open("/root/novel/state/video/schedule.json"))["rotasi"].get("next")
    except Exception: pass
    try:
        import urllib.request
        urllib.request.urlopen("http://localhost:20128/", timeout=3)
        out["gateway"] = True
    except Exception: out["gateway"] = False
    # active tasks (baca dari /api/tasks logic = baca())
    out["active_tasks"] = [
        {"id": t["id"], "title": t.get("title",""), "assignee": t.get("assignee"), "status": t["status"]}
        for t in baca() if t.get("status") in ("running","ready","scheduled")][:20]
    # agents tim novel (static)
    for r in ["Bao","Yan","Tutu","Sage","Alkemis"]:
        out["agents"].append({"id": r.lower(), "name": r, "type": "kritikus", "role": r})
    return out
```
Register di `do_GET`: `elif path == "/api/swarm": self._json(baca_swarm())`.

## 5. LANGKAH EKSEKUSI (anchor spesifik di board)
1. Helper `baca_swarm()` (di atas) — tambah setelah `baca_info_header()` (~baris 448).
2. Endpoint: `elif path == "/api/swarm":` — dekat `elif path == "/api/video-schedule":` (~baris 2308).
3. Tab: `<button class="tab swarm" data-proj="swarm">🐝 Swarm</button>` — setelah tab `video` (~1393).
4. View div: `<div id="view-swarm" style="display:none"></div>` — setelah `view-video` (~1422).
5. CSS `#view-swarm` (kartu kpi + grid sub-panel + bar provider + map) — setelah CSS `#view-video`.
6. JS `muatSwarm()/renderSwarmPanel()/startSwarmRefresh()/stopSwarmRefresh()` (pola `muatVideo`).
7. **terapkanView: tambah `'swarm':['swarm']` ke map `views` + `all=[...'swarm']` + branch
   `else if (projAktif === 'swarm') startSwarmRefresh();` + stop list.** (data-driven, baris ~1662-1686)
8. Init: `muatSwarm()` + (opsional) refresh 60s.
9. Restart :8081 (aman): `pkill -9 -f "python3 /root/kanban_board_dalang.py --serve"` →
   launch `/opt/hermes-agent/bin/python3 /root/kanban_board_dalang.py --serve` (bg).
   SO_REUSEADDR ada.

## 6. VERIFY CHECKLIST
- [ ] `python3 -c "compile(open('/root/kanban_board_dalang.py').read(),'x','exec')"` OK
- [ ] `curl /api/swarm` = 200 + `kpi.provider.total==10`, `kpi.cron.total==18`, `active_tasks` <20
- [ ] `curl / | grep -c view-swarm` ≥ 1
- [ ] `curl / | grep -c 'data-proj="swarm"'` = 1
- [ ] `node --check` JS yang di-emit (extract `muatSwarm` area)
- [ ] server 8081 = 200 (instance baru, bukan lama — endpoint 200 buktinya)

## 7. PITFALL
- f-string: JS brace = `{{ }}`. Panel >40 baris → /tmp/new_fn.py + replace line-range (JANGAN patch tool).
- terapkanView: SEMUA branch + stop semua `stopXxxRefresh()` — lupa 1 = panel nyangkut.
- restart: JANGAN `pkill -f kanban_board` (self-kill). endpoint 404 padahal / 200 = instance lama.
- data source: path beneran (provider report bisa 0 provider kalau file hilang → default empty, jangan crash).
- active_tasks: `baca()` udah ada di scope (return semua tasks) — reuse, jangan query ulang DB.

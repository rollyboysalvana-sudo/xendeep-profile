#!/usr/bin/env python3
"""
gen_brainstorm_dashboard.py — generate /root/kanban_mods/brainstorm_dashboard.html

Per BRAINSTORM-DASHBOARD-BRIEF.md:
- 7 modul JS (M1 KPI, M2 Providers, M3 Tokens, M4 Pipeline, M5 Cron, M6 Org, M7 Activity)
- static JSON data embedded inline (CORS-safe: browser can't fetch file:// JSON)
- /api/swarm fetched live from board :8081 (with graceful fallback when offline)
- dark theme, responsive, machine values in monospace

Usage: python3 gen_brainstorm_dashboard.py
"""
import json
import os

BASE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(BASE, "brainstorm_dashboard.html")
CRON_JOBS = "/root/.hermes/profiles/xendeep/cron/jobs.json"


def load_json(path, default):
    try:
        with open(path, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return default


def main():
    provider_quota = load_json(os.path.join(BASE, "provider_quota_state_report.json"), {})
    quota_router = load_json(os.path.join(BASE, "quota_router_report.json"), {})
    exhaustion = load_json(os.path.join(BASE, "exhaustion_predictor_report.json"), {})
    ide_plan = load_json(os.path.join(BASE, "IDE-PLAN.json"), {})
    with open(CRON_JOBS, "r", encoding="utf-8") as f:
        cron_jobs = json.load(f)
    jobs = cron_jobs.get("jobs", [])

    embedded = {
        "provider_quota": provider_quota,
        "quota_router": quota_router,
        "exhaustion": exhaustion,
        "ide_plan": ide_plan,
        "cron_jobs": jobs,
    }
    embedded_json = json.dumps(embedded, ensure_ascii=False)
    # safe for inline <script>: prevent </script> breakout
    embedded_json = embedded_json.replace("</", "<\\/")

    ts = provider_quota.get("generated_at", "n/a")

    html = HTML_TEMPLATE
    html = html.replace("__EMBEDDED_JSON__", embedded_json)
    html = html.replace("__PROVIDER_QUOTA_TS__", str(ts))
    with open(OUT, "w", encoding="utf-8") as f:
        f.write(html)
    print(f"wrote {OUT} ({os.path.getsize(OUT)} bytes)")


HTML_TEMPLATE = r"""<!DOCTYPE html>
<html lang="id">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Brainstorm Dashboard — xEndEep</title>
<script src="https://unpkg.com/marked/marked.min.js"></script>
<style>
/* ============ DESIGN TOKENS (Paperclip-style :root custom props) ============ */
:root{
  --bg:#0b0d12; --bg2:#11141c; --panel:#151926; --panel2:#1a2030;
  --ink:#e7ecf5; --muted:#8a94a8; --line:#232a3b;
  --green:#34d399; --yellow:#fbbf24; --red:#f87171; --blue:#60a5fa; --orange:#fb923c; --gray:#6b7280;
  --mono:ui-monospace,SFMono-Regular,Menlo,Consolas,monospace;
  --sans:system-ui,-apple-system,'Segoe UI',Roboto,sans-serif;
}
*{box-sizing:border-box}
html,body{margin:0;padding:0;background:var(--bg);color:var(--ink);font-family:var(--sans);font-size:14px;line-height:1.45}
a{color:var(--blue);text-decoration:none}
h1{font-size:18px;margin:0}
h2{font-size:13px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);margin:0 0 10px;font-weight:600}
.mono{font-family:var(--mono);font-size:12px}
.wrap{max-width:1280px;margin:0 auto;padding:14px}
.topbar{display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid var(--line);margin-bottom:14px}
.topbar .dot{width:8px;height:8px;border-radius:50%;background:var(--gray);display:inline-block}
.topbar .dot.live{background:var(--green);box-shadow:0 0 8px var(--green)}
.topbar .sub{color:var(--muted);font-size:12px}
/* ============ LAYOUT (shadcn-style: sidebar kiri + main content) ============ */
.app{display:grid;grid-template-columns:220px 1fr;min-height:100vh;max-width:none}
@media(max-width:860px){.app{grid-template-columns:1fr}}
.sidebar{background:var(--bg2);border-right:1px solid var(--line);padding:14px 10px;position:sticky;top:0;align-self:start;height:100vh;overflow-y:auto}
@media(max-width:860px){.sidebar{position:static;height:auto;border-right:none;border-bottom:1px solid var(--line)}}
.brand{font-size:15px;font-weight:700;padding:6px 10px 12px;display:flex;align-items:center;gap:8px}
.brand small{color:var(--muted);font-weight:400;font-size:11px;font-family:var(--mono)}
.navmain{display:flex;flex-direction:column;gap:2px;margin-bottom:12px}
.navitem{display:flex;align-items:center;gap:8px;padding:8px 10px;border-radius:8px;font-size:13px;color:var(--muted);cursor:pointer;user-select:none}
.navitem:hover{background:var(--panel);color:var(--ink)}
.navitem.active{background:var(--panel);color:var(--ink);font-weight:600}
.navitem .ic{width:18px;text-align:center;font-size:14px}
.navitem .n{margin-left:auto;font-family:var(--mono);font-size:10px;color:var(--muted)}
.navsec{font-size:10px;text-transform:uppercase;letter-spacing:.08em;color:var(--muted);padding:10px 10px 4px;font-weight:600}
.teambox{border:1px solid var(--line);border-radius:8px;padding:8px 10px;background:var(--panel);margin-top:8px}
.teambox .lbl{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin-bottom:4px}
.teambox .val{font-family:var(--mono);font-size:12px}
.content{padding:14px;min-width:0}
.grid{display:grid;grid-template-columns:1fr;gap:12px}
@media(min-width:900px){.grid{grid-template-columns:1fr 1fr}.mod-full{grid-column:1/-1}}
.grid .mod.hide{display:none}
@media(max-width:860px){.grid{grid-template-columns:1fr}}
.topbar{display:flex;align-items:center;gap:12px;padding:10px 0;border-bottom:1px solid var(--line);margin-bottom:14px;flex-wrap:wrap}
.topbar .dot{width:8px;height:8px;border-radius:50%;background:var(--gray);display:inline-block}
/* ============ MODULE CARDS ============ */
.mod{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:14px}
.mod h2{display:flex;justify-content:space-between;align-items:center}
.mod h2 .asof{font-size:10px;text-transform:none;letter-spacing:0;color:var(--muted);font-family:var(--mono);font-weight:400}
/* ============ M1 KPI STRIP (shadcn 5-grid) ============ */
.kpis{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
@media(min-width:700px){.kpis{grid-template-columns:repeat(3,1fr)}}
@media(min-width:1000px){.kpis{grid-template-columns:repeat(5,1fr)}}
.kpi{background:var(--bg2);border:1px solid var(--line);border-radius:8px;padding:10px}
.kpi .v{font-family:var(--mono);font-size:18px;font-weight:700}
.kpi .l{font-size:10px;color:var(--muted);text-transform:uppercase;letter-spacing:.06em;margin-top:2px}
.kpi .s{font-size:10px;color:var(--muted);margin-top:4px;font-family:var(--mono)}
.kpi.ok .v{color:var(--green)} .kpi.warn .v{color:var(--yellow)} .kpi.bad .v{color:var(--red)}
.kpi.run .v{color:var(--blue)}
/* ============ BADGES (konsisten: success=green, failed=red, running=blue, awaiting=orange) ============ */
.badge{display:inline-block;padding:2px 8px;border-radius:99px;font-size:11px;font-weight:600;font-family:var(--mono);border:1px solid transparent}
/* success (green) */
.b-success,.b-live,.b-on,.b-healthy,.b-route,.b-ok{color:var(--green);border-color:var(--green)}
/* failed (red) */
.b-failed,.b-exhausted,.b-off,.b-blocked,.b-L{color:var(--red);border-color:var(--red)}
/* running (blue) */
.b-running,.b-active{color:var(--blue);border-color:var(--blue)}
/* awaiting (orange) */
.b-awaiting,.b-waiting,.b-scheduled,.b-degraded,.b-paused{color:var(--orange);border-color:var(--orange)}
/* neutral (yellow/gray) */
.b-medium{color:var(--yellow);border-color:var(--yellow)}
.b-planned,.b-high{color:var(--blue);border-color:var(--blue)}
.b-gray,.b-inactive,.b-parked,.b-rejected,.b-low{color:var(--gray);border-color:var(--gray)}
table{width:100%;border-collapse:collapse;font-size:12px}
th{color:var(--muted);text-transform:uppercase;font-size:10px;letter-spacing:.06em;text-align:left;padding:6px 8px;border-bottom:1px solid var(--line);white-space:nowrap}
td{padding:6px 8px;border-bottom:1px solid var(--line);vertical-align:middle}
td.num,th.num{text-align:right;font-family:var(--mono)}
tr:hover td{background:var(--bg2)}
.tablewrap{overflow-x:auto}
/* ============ FILTERS ============ */
.filters{display:flex;flex-wrap:wrap;gap:6px;margin-bottom:10px}
.filters select,.filters input,.filters button{background:var(--bg2);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:5px 8px;font-size:12px;font-family:var(--mono)}
.filters button{cursor:pointer}
.filters button:hover{border-color:var(--blue)}
/* ============ BARS (M3 token breakdown) ============ */
.bar-row{display:grid;grid-template-columns:220px 1fr 70px;gap:8px;align-items:center;margin-bottom:5px;font-size:12px}
@media(max-width:560px){.bar-row{grid-template-columns:110px 1fr 60px}}
.bar-row .lbl{overflow:hidden;text-overflow:ellipsis;white-space:nowrap;font-family:var(--mono);color:var(--muted)}
.bar-track{background:var(--bg2);border-radius:4px;height:14px;overflow:hidden}
.bar-fill{height:100%;background:var(--blue);border-radius:4px}
.bar-row .val{font-family:var(--mono);text-align:right}
/* ============ PIPELINE (M4) ============ */
.pipe{display:grid;grid-template-columns:repeat(5,1fr);gap:8px;overflow-x:auto}
@media(max-width:700px){.pipe{grid-template-columns:repeat(2,1fr)}}
.pipecol{background:var(--bg2);border:1px solid var(--line);border-radius:8px;padding:8px;min-height:120px}
.pipecol h3{font-size:11px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin:0 0 8px;display:flex;justify-content:space-between}
.pipecol h3 .cnt{font-family:var(--mono)}
.card{background:var(--panel2);border:1px solid var(--line);border-radius:6px;padding:7px;margin-bottom:6px;font-size:12px;cursor:pointer}
.card:hover{border-color:var(--blue)}
.card .t{font-weight:600;margin-bottom:3px}
.card .meta{display:flex;gap:4px;flex-wrap:wrap;font-size:10px}
.prog{height:8px;background:var(--bg2);border-radius:4px;overflow:hidden;margin:10px 0}
.prog .f{height:100%;background:var(--green)}
/* ============ ORG (M6) ============ */
.orggrid{display:grid;grid-template-columns:repeat(2,1fr);gap:8px}
@media(min-width:700px){.orggrid{grid-template-columns:repeat(4,1fr)}}
.orgcard{background:var(--bg2);border:1px solid var(--line);border-radius:8px;padding:10px;text-align:center}
.orgcard .name{font-weight:700;margin-bottom:2px}
.orgcard .m{font-family:var(--mono);font-size:11px;color:var(--muted)}
.orgcard .st{margin-top:4px}
/* ============ ACTIVITY (M7) ============ */
.log{max-height:260px;overflow-y:auto;font-family:var(--mono);font-size:11px}
.log .item{padding:4px 6px;border-bottom:1px solid var(--line);display:flex;gap:8px}
.log .ts{color:var(--muted);white-space:nowrap}
.log .src{color:var(--orange);white-space:nowrap}
.log .err .txt{color:var(--red)}
/* ============ MISC ============ */
.note{font-size:11px;color:var(--muted);margin-top:8px}
.warn-box{background:rgba(248,113,113,.08);border:1px solid var(--red);border-radius:8px;padding:8px 10px;margin-top:10px;font-size:12px}
.warn-box b{color:var(--red)}
.summary-cards{display:grid;grid-template-columns:repeat(2,1fr);gap:8px;margin-bottom:10px}
@media(min-width:700px){.summary-cards{grid-template-columns:repeat(5,1fr)}}
.hidden{display:none}
#swarm-status{font-family:var(--mono);font-size:11px;color:var(--muted)}
/* ============ M8 AI BRAINSTORM ASSISTANT ============ */
.ai-chat{display:flex;flex-direction:column;gap:8px}
.ai-log{max-height:340px;overflow-y:auto;font-size:12px;display:flex;flex-direction:column;gap:8px;padding:2px}
.ai-msg{border:1px solid var(--line);border-radius:8px;padding:8px 10px;background:var(--bg2)}
.ai-msg.user{border-left:3px solid var(--blue)}
.ai-msg.assistant{border-left:3px solid var(--green)}
.ai-msg .who{font-size:10px;text-transform:uppercase;letter-spacing:.06em;color:var(--muted);margin-bottom:4px;font-weight:600}
.ai-msg .body{white-space:pre-wrap;word-break:break-word}
.ai-msg .body p{margin:4px 0}
.ai-msg .body code{font-family:var(--mono);background:var(--panel);padding:1px 4px;border-radius:4px;font-size:11px}
.ai-msg .body pre{background:var(--panel);border:1px solid var(--line);border-radius:6px;padding:8px;overflow-x:auto;font-size:11px}
.ai-plan{border:1px solid var(--blue);border-radius:8px;padding:10px;background:rgba(96,165,250,.06);margin-top:6px}
.ai-plan .ph{font-weight:700;font-size:12px;margin-bottom:6px;display:flex;justify-content:space-between;gap:8px;align-items:center}
.ai-plan .row{display:flex;gap:6px;flex-wrap:wrap;margin-bottom:6px;font-size:11px}
.ai-plan .row .k{color:var(--muted);min-width:64px;text-transform:uppercase;font-size:10px;letter-spacing:.06em;padding-top:2px}
.ai-plan .desc{font-size:12px;color:var(--ink);white-space:pre-wrap;margin-bottom:6px}
.btn-apply{background:var(--blue);color:#0b0d12;border:none;border-radius:6px;padding:6px 10px;font-size:11px;font-weight:700;cursor:pointer;font-family:var(--mono)}
.btn-apply:hover{filter:brightness(1.15)}
.btn-apply.done{background:var(--green);cursor:default}
.ai-input{display:flex;gap:6px;margin-top:8px}
.ai-input textarea{flex:1;background:var(--bg2);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:8px 10px;font-size:12px;font-family:var(--mono);resize:vertical;min-height:56px}
.ai-input textarea:focus{outline:none;border-color:var(--blue)}
.btn-send{background:var(--panel2);color:var(--ink);border:1px solid var(--line);border-radius:6px;padding:8px 12px;font-size:12px;cursor:pointer;font-family:var(--mono);align-self:flex-end}
.btn-send:hover{border-color:var(--blue)}
.btn-send:disabled{opacity:.5;cursor:default}
</style>
</head>
<body>
<div class="app">
  <aside class="sidebar">
    <div class="brand">🧠 Brainstorm <small>xEndEep</small></div>
    <nav class="navmain" id="nav-main"></nav>
    <div class="navsec">Team / Switcher</div>
    <div class="teambox">
      <div class="lbl">Team</div>
      <div class="val">xEndEep (8 profil)</div>
      <div class="lbl" style="margin-top:8px">Manager</div>
      <div class="val">Xendeep</div>
    </div>
  </aside>
  <main class="content">
  <div class="topbar">
    <h1>🧠 Brainstorm Dashboard</h1>
    <span id="swarm-status"><span class="dot" id="swarm-dot"></span> /api/swarm: checking…</span>
    <span class="sub">xEndEep internal — data as of <span class="mono">__PROVIDER_QUOTA_TS__</span></span>
  </div>
  <div class="grid">
    <div class="mod mod-full" id="mod-kpi"></div>
    <div class="mod mod-full" id="mod-providers"></div>
    <div class="mod" id="mod-tokens"></div>
    <div class="mod" id="mod-pipeline"></div>
    <div class="mod" id="mod-cron"></div>
    <div class="mod" id="mod-org"></div>
    <div class="mod mod-full" id="mod-activity"></div>
    <div class="mod mod-full" id="mod-ai"></div>
  </div>
  </main>
</div>

<script>
/* ====================================================================
   EMBEDDED DATA (static JSON snapshots — CORS-safe inline)
   ==================================================================== */
const DATA = __EMBEDDED_JSON__;

/* ====================================================================
   MODULE PATTERN: each module = object {id, el, data(), render()}
   Dashboard controller renders all modules; add/remove = edit array.
   ==================================================================== */
const E = DATA;

/* ---------- helpers ---------- */
function el(tag, cls, html){ const n = document.createElement(tag); if(cls) n.className = cls; if(html!=null) n.innerHTML = html; return n; }
function fmtTok(n){ if(n==null) return '—'; if(n>=1e9) return (n/1e9).toFixed(1)+'B'; if(n>=1e6) return (n/1e6).toFixed(1)+'M'; if(n>=1e3) return (n/1e3).toFixed(1)+'k'; return String(n); }
function fmtPct(n){ return n==null ? '—' : n+'%'; }
function trustBadge(rate){ if(rate==null) return '<span class="badge b-gray">?</span>'; if(rate<0.05) return '<span class="badge b-high">H</span>'; if(rate<0.15) return '<span class="badge b-medium">M</span>'; return '<span class="badge b-L">L</span>'; }
function badge(cls, txt){ return '<span class="badge '+cls+'">'+txt+'</span>'; }
function statusCls(s){ /* konsisten: success=green, failed=red, running=blue, awaiting=orange */
  const m={
    live:'b-live', on:'b-on', healthy:'b-live', route:'b-live', ok:'b-ok',
    active:'b-active', running:'b-running', success:'b-success',
    failed:'b-failed', exhausted:'b-exhausted', off:'b-failed', blocked:'b-failed',
    awaiting:'b-awaiting', waiting:'b-awaiting', scheduled:'b-awaiting',
    degraded:'b-degraded', paused:'b-paused',
    inactive:'b-gray', parked:'b-parked', rejected:'b-rejected', planned:'b-planned'
  }; return m[s]||'b-gray'; }
function impactBadge(i){ const m={'high':'b-high','very high':'b-high','medium':'b-medium','low':'b-low'}; return m[i]||'b-gray'; }

/* ====================================================================
   M1: KPI STRIP
   ==================================================================== */
const M1_KPI = {
  id:'mod-kpi',
  data(){
    const kpi = window.__swarmKpi || {};
    const rq = E.quota_router.summary || {};
    const pq = E.provider_quota;
    let calls=0, tokens=0, err=0, ok=0;
    (pq.entries||[]).forEach(e=>{ calls+=e.calls_24h||0; tokens+=e.tokens_total_24h||0; err+=e.err||0; ok+=e.ok||0; });
    const errRate = (calls-err>0) ? (err/(calls-err+err))*100 : 0;
    const activeCron = E.cron_jobs.filter(j=>j.enabled).length;
    return {
      providersHealthy: kpi.providers_healthy ?? null,
      providersTotal: kpi.providers_total ?? null,
      cronActive: kpi.cron_active ?? activeCron,
      cronTotal: kpi.cron_total ?? E.cron_jobs.length,
      gatewayLive: kpi.gateway_live ?? null,
      gatewayPort: kpi.gateway_port ?? 20128,
      calls, errRate, tokens,
      routable: rq.routable, exhausted: rq.exhausted,
      primary: rq.primary_recommendation
    };
  },
  render(d){
    const c = el('div');
    c.appendChild(el('h2','', '<span>KPI Strip</span><span class="asof">live: /api/swarm</span>'));
    const grid = el('div','kpis');
    // 5-card shadcn grid: label (muted) + value (bold, colored) + sub
    const put=(v,l,cls,sub)=>{
      const k=el('div','kpi '+(cls||''));
      k.innerHTML='<div class="l">'+l+'</div><div class="v">'+v+'</div>'+(sub?'<div class="s">'+sub+'</div>':'');
      grid.appendChild(k);
    };
    put((d.providersHealthy??'–')+' / '+(d.providersTotal??'–'),'providers healthy','ok','routable '+d.routable);
    put(d.calls.toLocaleString(),'calls 24h','run','err rate '+d.errRate.toFixed(1)+'%');
    put(fmtTok(d.tokens),'tokens 24h','','across '+(E.provider_quota.entries||[]).length+' model rows');
    put(d.cronActive+' / '+d.cronTotal,'cron active','run', (d.cronTotal-d.cronActive)+' paused');
    put(d.gatewayLive==null?'–':(d.gatewayLive?'LIVE':'STOPPED'),'gateway :'+d.gatewayPort, d.gatewayLive?'ok':(d.gatewayLive===false?'bad':''), 'primary rec: '+(d.primary||'—'));
    c.appendChild(grid);
    c.appendChild(el('div','note','Router summary: <span class="mono">'+d.routable+' routable · '+d.exhausted+' exhausted</span> · primary recommendation: <b>'+ (d.primary||'—') +'</b>'));
    document.getElementById(this.id).appendChild(c);
  }
};

/* ====================================================================
   M2: PROVIDER / MODEL LIST
   ==================================================================== */
const M2_PROVIDERS = {
  id:'mod-providers',
  filters:{provider:'',status:'',search:''},
  data(){
    const entries = E.provider_quota.entries||[];
    // attach live status from swarm providers[] if present
    const liveMap = {}; (window.__swarmProviders||[]).forEach(p=>{ liveMap[p.name]=p; });
    return entries.map(e=>{
      const live = liveMap[e.provider]||{};
      // status normalisasi: healthy (green) | running (blue) | degraded (orange/awaiting) | failed (red)
      let status = live.status || (e.error_rate>0.15?'failed':'healthy');
      if(status==='exhausted'||status==='off') status='failed';
      if(status==='paused'||status==='scheduled') status='awaiting';
      if(status==='ok') status='healthy';
      const latency = live.last_ms!=null ? live.last_ms : null;
      const trust = e.error_rate<0.05?'H':(e.error_rate<0.15?'M':'L');
      return {...e, status, latency, trust,
        calls: live.calls ?? e.calls_24h,
        tokens: live.last_ms!=null ? (live.calls??e.calls_24h) : null };
    });
  },
  render(rows){
    const c = el('div');
    const f=this.filters;
    c.appendChild(el('h2','', '<span>Provider / Model List</span><span class="asof">embedded snapshot · live overlay</span>'));
    const filters = el('div','filters');
    const provs=[...new Set(rows.map(r=>r.provider))].sort();
    const selP=el('select'); selP.innerHTML='<option value="">all providers</option>'+provs.map(p=>'<option value="'+p+'"'+(f.provider===p?' selected':'')+'>'+p+'</option>').join('');
    const selS=el('select'); selS.innerHTML=['','healthy','failed','degraded','awaiting'].map(s=>'<option value="'+s+'"'+(f.status===s?' selected':'')+'>'+(s||'all status')+'</option>').join('');
    const inp=el('input'); inp.placeholder='filter model…'; inp.value=f.search;
    const clear=el('button','','reset');
    [selP,selS,inp,clear].forEach(x=>filters.appendChild(x));
    const apply=()=>{ f.provider=selP.value; f.status=selS.value; f.search=inp.value.toLowerCase(); paint(); };
    selP.onchange=apply; selS.onchange=apply; inp.oninput=apply;
    clear.onclick=()=>{ f.provider='';f.status='';f.search=''; selP.value='';selS.value='';inp.value=''; paint(); };
    c.appendChild(filters);
    const paint=()=>{
      const body=c.querySelector('.tablewrap'); if(body) body.remove();
      const filtered=rows.filter(r=>(!f.provider||r.provider===f.provider)&&(!f.status||r.status===f.status)&&(!f.search||(r.model||'').toLowerCase().includes(f.search)));
      const t=el('table');
      t.innerHTML='<thead><tr><th>provider</th><th>model</th><th>status</th><th>trust</th><th class="num">calls 24h</th><th class="num">tokens 24h</th><th class="num">err rate</th><th class="num">lat ms</th></tr></thead>';
      const tb=el('tbody');
      filtered.forEach(r=>{
        const tr=el('tr');
        tr.innerHTML='<td class="mono">'+r.provider+'</td><td class="mono">'+(r.model||'—')+'</td><td>'+badge(statusCls(r.status),r.status)+'</td><td>'+trustBadge(r.error_rate)+'</td><td class="num">'+(r.calls_24h??'—').toLocaleString()+'</td><td class="num">'+fmtTok(r.tokens_total_24h)+'</td><td class="num"'+(r.error_rate>0.1?' style="color:var(--red);font-weight:700"':'')+'>'+ (r.error_rate==null?'—':(r.error_rate*100).toFixed(1)+'%') +'</td><td class="num">'+(r.latency??'—')+'</td>';
        tb.appendChild(tr);
      });
      t.appendChild(tb);
      const tw=el('div','tablewrap'); tw.appendChild(t);
      c.appendChild(tw);
      const nb=c.querySelector('.note'); if(nb) nb.remove();
      c.appendChild(el('div','note','showing '+filtered.length+' / '+rows.length+' model rows · trust: H <5% · M <15% · L ≥15% error_rate'));
    };
    paint();
    document.getElementById(this.id).appendChild(c);
  }
};

/* ====================================================================
   M3: TOKEN MANAGEMENT / COST
   ==================================================================== */
const M3_TOKENS = {
  id:'mod-tokens',
  data(){
    // tokens per model (aggregate by model across providers)
    const byModel={};
    (E.provider_quota.entries||[]).forEach(e=>{
      const k=(e.model||'?')+' @ '+e.provider;
      byModel[k]=(byModel[k]||0)+(e.tokens_total_24h||0);
    });
    const models=Object.entries(byModel).filter(([,v])=>v>0).sort((a,b)=>b[1]-a[1]).slice(0,12);
    const maxTok=models.length?models[0][1]:1;
    const exMap={}; (E.exhaustion.providers||[]).forEach(p=>exMap[p.provider]=p);
    const rq=E.quota_router;
    // exhaustion warnings: exhausted or predicted < 2h from snapshot
    const nowMs = Date.now();
    const snapMs = Date.parse(E.exhaustion.summary?.now) || 0;
    const preds=(E.exhaustion.providers||[]).filter(p=>p.predicted_exhausted_at && p.predicted_exhausted_at<nowMs+2*3600*1000);
    const warns=[...preds];
    (E.exhaustion.providers||[]).forEach(p=>{ if(p.is_exhausted && !warns.find(w=>w.provider===p.provider)) warns.push(p); });
    return {models, maxTok, exMap, rq, warns, summary:rq.summary||{}};
  },
  render(d){
    const c=el('div');
    c.appendChild(el('h2','', '<span>Token Mgmt / Cost</span><span class="asof">exhaustion snapshot embedded</span>'));
    const sc=el('div','summary-cards');
    [['total',d.summary.total_providers],['routable',d.summary.routable],['exhausted',d.summary.exhausted],['avoid',d.summary.avoid],['inactive',d.summary.inactive]].forEach(([k,v])=>{
      const kpi=el('div','kpi '+(k==='exhausted'&&v>0?'bad':k==='routable'?'ok':''));
      kpi.innerHTML='<div class="v">'+(v??'—')+'</div><div class="l">'+k+'</div>';
      sc.appendChild(kpi);
    });
    // primary recommendation
    sc.style.gridTemplateColumns='repeat(6,1fr)';
    sc.appendChild(el('div','kpi ok','<div class="v">'+(d.summary.primary_recommendation||'—')+'</div><div class="l">primary rec</div>'));
    c.appendChild(sc);

    // bar chart tokens per model
    c.appendChild(el('h2','','tokens per model (24h)'));
    const bars=el('div');
    d.models.forEach(([k,v])=>{
      const pct=Math.max(2, v/d.maxTok*100);
      bars.appendChild(el('div','bar-row','<div class="lbl">'+k+'</div><div class="bar-track"><div class="bar-fill" style="width:'+pct+'%"></div></div><div class="val">'+fmtTok(v)+'</div>'));
    });
    c.appendChild(bars);

    // budget table per provider
    c.appendChild(el('h2','','budget / exhaustion per provider'));
    const t=el('table');
    t.innerHTML='<thead><tr><th>provider</th><th class="num">tokens 24h</th><th class="num">rate/hr</th><th class="num">remaining</th><th>state</th><th>predicted exhaustion</th></tr></thead>';
    const tb=el('tbody');
    (E.exhaustion.providers||[]).slice().sort((a,b)=>(b.is_exhausted?1:0)-(a.is_exhausted?1:0)).forEach(p=>{
      const tr=el('tr');
      const pred=p.predicted_exhausted_at? new Date(p.predicted_exhausted_at).toISOString().slice(0,16).replace('T',' ')+' UTC':'—';
      tr.innerHTML='<td class="mono">'+p.provider+'</td><td class="num">'+fmtTok(p.tokens_used_24h)+'</td><td class="num">'+fmtTok(p.usage_rate_per_hour||0)+'</td><td class="num">'+fmtPct(p.remaining_pct)+'</td><td>'+(p.is_exhausted?badge('b-failed','exhausted'):(p.pre_warm?badge('b-awaiting','pre-warm'):badge('b-success','ok')))+'</td><td class="mono"'+(p.is_exhausted?' style="color:var(--red)"':'')+'>'+pred+'</td>';
      tb.appendChild(tr);
    });
    t.appendChild(tb); c.appendChild(t);

    // warnings
    if(d.warns.length){
      const w=el('div','warn-box');
      w.innerHTML='<b>⚠ Exhaustion warning</b> (predicted < 2h from snapshot or already exhausted): '
        + d.warns.map(p=>'<span class="mono">'+p.provider+'</span> ('+(p.is_exhausted?'exhausted':'pre-warm '+fmtPct(p.remaining_pct))+')').join(' · ');
      c.appendChild(w);
    }
    c.appendChild(el('div','note','route scores: '+(E.quota_router.providers||[]).map(p=>p.provider+'<sup>'+p.rank+'</sup> ('+p.route_score+')').join(', ')));
    document.getElementById(this.id).appendChild(c);
  }
};

/* ====================================================================
   M4: BRAINSTORM PIPELINE (IDE-PLAN)
   ==================================================================== */
const M4_PIPELINE = {
  id:'mod-pipeline',
  cols:['discovered','active','planned','implemented','rejected'],
  filter:{impact:'',status:''},
  data(){
    const p=E.ide_plan||{};
    const map={discovered:p.discovered||[], active:p.active||[], planned:p.planned||[], implemented:p.implemented||[], rejected:(p.rejected||[]).concat(p.parked||[])};
    // normalize card fields
    const norm=(list,status)=>list.map((it,i)=>({id:it.id||status+'-'+(i+1), title:it.title||'—', desc:it.notes||it.description||'', impact:it.impact||it.priority||'', effort:it.effort||'', status, implemented_at:it.implemented_at||'', note:it.note||''}));
    const out={ discovered:norm(map.discovered,'discovered'), active:norm(map.active,'active'), planned:norm(map.planned,'planned'), implemented:norm(map.implemented,'implemented'), rejected:norm(map.rejected,'rejected') };
    // live: merge ideas saved by M4 form + M8 AI assistant (localStorage bx_ideas)
    try{
      const extra=JSON.parse(localStorage.getItem('bx_ideas')||'[]');
      extra.forEach(it=>{
        const col=out[it.status]||out.discovered;
        if(!col.find(x=>x.title===it.title||x.id===it.id)) col.unshift({id:it.id||'X-'+Date.now().toString(36), title:it.title, desc:it.description||'', impact:it.impact||'', effort:it.effort||'', status:it.status||'discovered', implemented_at:'', note:it.source||''});
      });
    }catch(_){}
    return out;
  },
  render(rows){
    const c=el('div');
    c.appendChild(el('h2','', '<span>Brainstorm Pipeline · IDE-PLAN</span><span class="asof">'+(E.ide_plan.generated_at||'')+'</span>'));
    const f=this.filter;
    const filters=el('div','filters');
    const selI=el('select'); selI.innerHTML=['','high','medium','low'].map(i=>'<option value="'+i+'"'+(f.impact===i?' selected':'')+'>'+(i||'all impact')+'</option>').join('');
    const selS=el('select'); selS.innerHTML=['','discovered','active','planned','implemented','rejected'].map(s=>'<option value="'+s+'"'+(f.status===s?' selected':'')+'>'+(s||'all columns')+'</option>').join('');
    filters.appendChild(selI); filters.appendChild(selS); c.appendChild(filters);
    selI.onchange=()=>{f.impact=selI.value; repaint();};
    selS.onchange=()=>{f.status=selS.value; repaint();};

    const pipe=el('div','pipe');
    const all={discovered:rows.discovered,active:rows.active,planned:rows.planned,implemented:rows.implemented,rejected:rows.rejected};
    const colNames={discovered:'discovered',active:'active',planned:'planned',implemented:'done',rejected:'rejected/parked'};
    Object.keys(all).forEach(key=>{
      const col=el('div','pipecol');
      const cards=all[key].filter(it=>(!f.impact||it.impact===f.impact)&&(!f.status||key===f.status));
      col.appendChild(el('h3','',colNames[key]+'<span class="cnt">'+all[key].length+'</span>'));
      if(cards.length===0) col.appendChild(el('div','note','(empty'+(f.impact?' — filtered':'')+')'));
      cards.forEach(it=>{
        const card=el('div','card');
        card.innerHTML='<div class="t">'+it.title+'</div>'
          +(it.impact?'<div class="meta"><span class="badge '+impactBadge(it.impact)+'">'+it.impact+'</span>'+(it.effort?'<span class="badge b-gray">'+it.effort+'</span>':'')+'</div>':'')
          +(it.implemented_at?'<div class="meta mono">'+it.implemented_at.slice(0,10)+'</div>':'')
          +((it.desc||it.note)?'<div class="note">'+(it.desc||it.note).slice(0,140)+( (it.desc||it.note).length>140?'…':'')+'</div>':'');
        card.title=it.desc||it.note||'';
        col.appendChild(card);
      });
      pipe.appendChild(col);
    });
    c.appendChild(pipe);

    // progress by status
    const total=Object.values(all).reduce((a,l)=>a+l.length,0)||1;
    const done=all.implemented.length;
    const prog=el('div','prog');
    prog.innerHTML='<div class="f" style="width:'+(done/total*100).toFixed(1)+'%"></div>';
    c.appendChild(prog);
    c.appendChild(el('div','note','implementation progress: '+done+' / '+total+' ('+(done/total*100).toFixed(0)+'%) · click card for full text · new ideas: form below'));

    // add-idea form (localStorage + console note per brief)
    const form=el('form');
    form.style.marginTop='8px';
    form.innerHTML='<div class="filters" style="margin-bottom:0">'
      +'<input id="ni-title" placeholder="judul ide" style="min-width:180px">'
      +'<input id="ni-desc" placeholder="deskripsi" style="min-width:220px">'
      +'<select id="ni-impact"><option>high</option><option selected>medium</option><option>low</option></select>'
      +'<select id="ni-effort"><option selected>S</option><option>M</option><option>L</option></select>'
      +'<button type="submit">+ simpan ide</button></div>';
    form.onsubmit=(ev)=>{
      ev.preventDefault();
      const item={id:'L-'+Date.now().toString(36), title:form.querySelector('#ni-title').value.trim(), description:form.querySelector('#ni-desc').value.trim(), impact:form.querySelector('#ni-impact').value, effort:form.querySelector('#ni-effort').value, status:'discovered', source:'dashboard form '+new Date().toISOString()};
      if(!item.title) return;
      try{ const arr=JSON.parse(localStorage.getItem('bx_ideas')||'[]'); arr.push(item); localStorage.setItem('bx_ideas',JSON.stringify(arr)); }catch(_){}
      console.log('[brainstorm-dashboard] new idea saved (localStorage bx_ideas) — IDE-PLAN.json update via generator:', JSON.stringify(item,null,2));
      all.discovered.unshift(item);
      repaint();
    };
    c.appendChild(form);

    function repaint(){
      const old=c.querySelector('.pipe'); if(old) old.remove();
      const p2=el('div','pipe');
      Object.keys(all).forEach(key=>{
        const col=el('div','pipecol');
        const cards=all[key].filter(it=>(!f.impact||it.impact===f.impact)&&(!f.status||key===f.status));
        col.appendChild(el('h3','',colNames[key]+'<span class="cnt">'+all[key].length+'</span>'));
        if(cards.length===0) col.appendChild(el('div','note','(empty'+(f.impact?' — filtered':'')+')'));
        cards.forEach(it=>{
          const card=el('div','card');
          card.innerHTML='<div class="t">'+it.title+'</div>'
            +(it.impact?'<div class="meta"><span class="badge '+impactBadge(it.impact)+'">'+it.impact+'</span>'+(it.effort?'<span class="badge b-gray">'+it.effort+'</span>':'')+'</div>':'')
            +((it.desc||it.note)?'<div class="note">'+(it.desc||it.note).slice(0,140)+( (it.desc||it.note).length>140?'…':'')+'</div>':'');
          card.title=it.desc||it.note||'';
          col.appendChild(card);
        });
        p2.appendChild(col);
      });
      const noteEl=c.querySelector('.note');
      c.insertBefore(p2, c.querySelector('form'));
      // restore progress note
    }
    document.getElementById(this.id).appendChild(c);
  }
};

/* ====================================================================
   M5: CRON / ROUTINES
   ==================================================================== */
const M5_CRON = {
  id:'mod-cron',
  filter:{provider:'',status:''},
  data(){
    const jobs=E.cron_jobs||[];
    const enriched=jobs.map(j=>({
      name:j.name, model:j.model||'—', provider:j.provider||'—',
      skills:(j.skills&&j.skills.length)?j.skills.join(', '):'—',
      enabled:!!j.enabled, status:j.enabled?'active':'paused',
      last_run:j.last_run_at||'—', next_run:j.next_run_at||'—', state:j.state||''
    }));
    const active=enriched.filter(j=>j.status==='active').length;
    return {rows:enriched, active, paused:enriched.length-active};
  },
  render(d){
    const c=el('div');
    c.appendChild(el('h2','', '<span>Cron / Routines</span><span class="asof">'+d.active+' active · '+d.paused+' paused</span>'));
    const f=this.filter;
    const filters=el('div','filters');
    const provs=[...new Set(d.rows.map(r=>r.provider))].filter(p=>p!=='—').sort();
    const selP=el('select'); selP.innerHTML='<option value="">all providers</option>'+provs.map(p=>'<option value="'+p+'"'+(f.provider===p?' selected':'')+'>'+p+'</option>').join('');
    const selS=el('select'); selS.innerHTML=['','active','paused'].map(s=>'<option value="'+s+'"'+(f.status===s?' selected':'')+'>'+(s||'all status')+'</option>').join('');
    selP.onchange=()=>{f.provider=selP.value;paint();}; selS.onchange=()=>{f.status=selS.value;paint();};
    filters.appendChild(selP); filters.appendChild(selS); c.appendChild(filters);
    const paint=()=>{
      const old=c.querySelector('.tablewrap'); if(old) old.remove();
      const rows=d.rows.filter(r=>(!f.provider||r.provider===f.provider)&&(!f.status||r.status===f.status));
      const t=el('table');
      t.innerHTML='<thead><tr><th>name</th><th>model</th><th>provider</th><th>skills</th><th>status</th><th>last run</th><th>next run</th></tr></thead>';
      const tb=el('tbody');
      rows.forEach(r=>{
        const tr=el('tr');
        tr.innerHTML='<td class="mono">'+r.name+'</td><td class="mono">'+r.model+'</td><td class="mono">'+r.provider+'</td><td class="mono" style="max-width:220px;overflow:hidden;text-overflow:ellipsis" title="'+r.skills+'">'+r.skills+'</td><td>'+badge(r.status==='active'?'b-active':'b-paused',r.status)+'</td><td class="mono">'+(r.last_run!=='—'?r.last_run.slice(0,16).replace('T',' '):'—')+'</td><td class="mono">'+(r.next_run!=='—'?r.next_run.slice(0,16).replace('T',' '):'—')+'</td>';
        tb.appendChild(tr);
      });
      t.appendChild(tb);
      const tw=el('div','tablewrap'); tw.appendChild(t); c.appendChild(tw);
    };
    paint();
    document.getElementById(this.id).appendChild(c);
  }
};

/* ====================================================================
   M6: ORG CHART / TEAM
   ==================================================================== */
const M6_ORG = {
  id:'mod-org',
  PROFILES:['xendeep','tike','zork','kurasi','swarm-dash','riset','rezer','novel'],
  data(){
    const agents=window.__swarmAgents||[];
    const profiles=agents.filter(a=>a.type==='profile'||a.type==='worker'||a.type==='gateway');
    const cards=this.PROFILES.map(p=>{
      const a=agents.find(x=>x.name===p || x.id===p || (x.name||'').toLowerCase().includes(p));
      return {name:p, found:!!a, status:a? (a.status==='live'||a.status==='on'?'live':'off'):'—', detail:a?(a.model||a.sched||''):'', last:a? (a.last_activity||a.last||'') : ''};
    });
    const liveCount=agents.filter(a=>a.status==='live'||a.status==='on').length;
    return {cards, agentCount:agents.length, liveCount};
  },
  render(d){
    const c=el('div');
    c.appendChild(el('h2','', '<span>Org / Team</span><span class="asof">'+d.liveCount+'/'+d.agentCount+' live · /api/swarm agents[]</span>'));
    const g=el('div','orggrid');
    d.cards.forEach(card=>{
      const n=el('div','orgcard');
      n.innerHTML='<div class="name">'+card.name+'</div><div class="m">'+(card.found?card.detail||'profile':'not in /api/swarm agents[]')+'</div><div class="st">'+(card.found? badge(statusCls(card.status),card.status): badge('b-gray','?'))+'</div>';
      g.appendChild(n);
    });
    c.appendChild(g);
    if(d.agentCount){
      const t=el('table');
      t.innerHTML='<thead><tr><th>id</th><th>name</th><th>type</th><th>status</th><th>sched</th></tr></thead>';
      const tb=el('tbody');
      window.__swarmAgents.forEach(a=>{
        const tr=el('tr');
        tr.innerHTML='<td class="mono">'+(a.id||'—')+'</td><td>'+a.name+'</td><td class="mono">'+(a.type||'—')+'</td><td>'+badge(statusCls(a.status),a.status)+'</td><td class="mono">'+(a.sched||'—')+'</td>';
        tb.appendChild(tr);
      });
      t.appendChild(tb); c.appendChild(t);
    } else {
      c.appendChild(el('div','note','/api/swarm tidak tersedia (offline) — agent map kosong'));
    }
    document.getElementById(this.id).appendChild(c);
  }
};

/* ====================================================================
   M7: ACTIVITY / EVENTS LOG
   ==================================================================== */
const M7_ACTIVITY = {
  id:'mod-activity',
  filter:{severity:'',provider:''},
  data(){
    const items=[];
    // 1) stream events
    (window.__swarmStream||[]).forEach(ev=>{
      items.push({ts:ev.ts||'', src:ev.src||'stream', text:ev.text||'', severity:ev.src==='error'?'error':'info', provider:''});
    });
    // 2) error log from provider entries (err > 0)
    (E.provider_quota.entries||[]).filter(e=>(e.err||0)>0).forEach(e=>{
      items.push({ts:E.provider_quota.generated_at||'', src:e.provider, text:'err='+e.err+' calls, error_rate='+(e.error_rate*100).toFixed(1)+'%', severity:'error', provider:e.provider});
    });
    // 3) state changes from exhaustion report
    (E.exhaustion.providers||[]).filter(p=>p.is_exhausted||p.pre_warm).forEach(p=>{
      items.push({ts:E.exhaustion.summary?.now||'', src:p.provider, text:p.is_exhausted?'state: EXHAUSTED ('+(p.basis||'')+')':'state: pre-warm required (remaining '+(p.remaining_pct||0)+'%)', severity:p.is_exhausted?'error':'warn', provider:p.provider});
    });
    items.sort((a,b)=>(a.severity==='error'?0:1)-(b.severity==='error'?0:1));
    return items;
  },
  render(items){
    const c=el('div');
    c.appendChild(el('h2','', '<span>Activity / Events</span><span class="asof">'+items.length+' items</span>'));
    const f=this.filter;
    const filters=el('div','filters');
    const selS=el('select'); selS.innerHTML=['','error','warn','info'].map(s=>'<option value="'+s+'"'+(f.severity===s?' selected':'')+'>'+(s||'all severity')+'</option>').join('');
    selS.onchange=()=>{f.severity=selS.value;paint();};
    filters.appendChild(selS); c.appendChild(filters);
    const paint=()=>{
      const old=c.querySelector('.log'); if(old) old.remove();
      const rows=items.filter(i=>!f.severity||i.severity===f.severity);
      const lg=el('div','log');
      rows.slice(0,60).forEach(i=>{
        const d=el('div','item'+(i.severity==='error'?' err':''));
        d.innerHTML='<span class="ts">'+i.ts+'</span><span class="src">['+(i.src||'—')+']</span><span class="txt">'+i.text+'</span>';
        lg.appendChild(d);
      });
      c.appendChild(lg);
    };
    paint();
    document.getElementById(this.id).appendChild(c);
  }
};

/* ====================================================================
   M8: AI BRAINSTORM ASSISTANT
   natural language input -> OMR :20128 (agnes/agnes-3.0-flash)
   -> suggested IDE-PLAN card + auto-add
   ==================================================================== */
const M8_AI = {
  id:'mod-ai',
  OMR:'http://localhost:20128/v1/chat/completions',
  MODEL:'agnes/agnes-3.0-flash',
  MASTER_PROMPT:[
    'You are the Brainstorm Assistant for the xEndEep team (Hermes Agent ecosystem: 8 profil + manager).',
    'The user describes an idea in natural language. You respond in Bahasa Indonesia, casually (bahasa gaul, "gk", "udah", etc).',
    'Then ALWAYS end with a JSON card inside a ```json code block, exactly this schema:',
    '{"title":"...","description":"...","impact":"high|medium|low","effort":"S|M|L","column":"discovered|active|planned"}',
    'Rules: title ≤ 80 chars; description 2-3 sentences; pick impact from {high,medium,low}; effort from {S,M,L};',
    'column: "discovered" for new ideas, "planned" if it should go to planning.',
    'Context: current IDE-PLAN pipeline columns = discovered, active, planned, implemented, rejected.'
  ].join('\n'),
  history:[],
  data(){ return {ready:true}; },
  _dom:null,
  render(){
    if(this._dom){ document.getElementById(this.id).appendChild(this._dom); return; }
    const c=el('div');
    c.appendChild(el('h2','', '<span>AI Brainstorm Assistant</span><span class="asof">'+this.MODEL+' via OMR :20128</span>'));
    const wrap=el('div','ai-chat');
    const log=el('div','ai-log');
    wrap.appendChild(log);
    const input=el('textarea'); input.placeholder='Contoh: "bikin cron buat auto-refresh dashboard tiap 5 menit"…';
    const send=el('button','btn-send','✈ kirim');
    const inpRow=el('div','ai-input');
    inpRow.appendChild(input); inpRow.appendChild(send);
    wrap.appendChild(inpRow);
    c.appendChild(wrap);
    document.getElementById(this.id).appendChild(c);

    const push=(who,html)=>{
      const m=el('div','ai-msg '+who);
      m.innerHTML='<div class="who">'+(who==='user'?'You':'Assistant')+'</div><div class="body">'+html+'</div>';
      log.appendChild(m); log.scrollTop=log.scrollHeight;
      return m;
    };

    const parsePlan=(txt)=>{
      const m=txt.match(/```json\s*([\s\S]*?)```/i);
      let raw=m?m[1]:txt;
      const b=raw.match(/\{[\s\S]*\}/); if(b) raw=b[0];
      try{
        const o=JSON.parse(raw);
        return {title:String(o.title||'').slice(0,120), description:String(o.description||'').slice(0,400),
          impact:['high','medium','low'].includes(o.impact)?o.impact:'medium',
          effort:['S','M','L'].includes(o.effort)?o.effort:'M',
          column:['discovered','active','planned'].includes(o.column)?o.column:'discovered'};
      }catch(_){ return null; }
    };

    const planEl=(plan,done)=>{
      const d=el('div','ai-plan');
      const impactCls=impactBadge(plan.impact);
      d.innerHTML='<div class="ph">💡 Suggested IDE-PLAN card <span class="badge '+impactCls+'">'+plan.impact+'</span></div>'
        +'<div class="desc">'+(plan.description||'—')+'</div>'
        +'<div class="row"><span class="k">Impact</span><span class="badge '+impactCls+'">'+plan.impact+'</span></div>'
        +'<div class="row"><span class="k">Effort</span>'+badge('b-gray',plan.effort)+'</div>'
        +'<div class="row"><span class="k">Column</span><span class="mono">'+plan.column+'</span></div>'
        +'<button class="btn-apply'+(done?' done':'')+'">'+(done?'✓ added to pipeline':'+ apply to IDE-PLAN')+'</button>';
      const btn=d.querySelector('.btn-apply');
      btn.onclick=()=>{
        const item={id:'AI-'+Date.now().toString(36), title:plan.title, description:plan.description, impact:plan.impact, effort:plan.effort, status:plan.column, source:'M8 AI assistant (OMR '+this.MODEL+') '+new Date().toISOString()};
        let added=false;
        try{
          const arr=JSON.parse(localStorage.getItem('bx_ideas')||'[]');
          arr.push(item); localStorage.setItem('bx_ideas',JSON.stringify(arr));
          added=true;
        }catch(_){}
        console.log('[brainstorm-dashboard] M8 AI idea auto-added — IDE-PLAN.json update via generator:', JSON.stringify(item,null,2));
        if(added){
          M8_AI._lastItem=item;
          try{ renderAll(); }catch(_){}
        }
        btn.classList.add('done'); btn.textContent='✓ added to pipeline';
      };
      return d;
    };

    const ask=async()=>{
      const q=input.value.trim(); if(!q) return;
      input.value='';
      push('user', q);
      this.history.push({role:'user',content:q});
      send.disabled=true; send.textContent='… thinking';
      let last=push('assistant','<span class="mono" style="color:var(--muted)">AI is thinking…</span>');
      try{
        const r=await fetch(this.OMR,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({
          model:this.MODEL,
          messages:[{role:'system',content:this.MASTER_PROMPT},...this.history.slice(-8)],
          temperature:0.4, max_tokens:700
        })});
        if(!r.ok) throw new Error('HTTP '+r.status);
        const j=await r.json();
        const txt=(j.choices&&j.choices[0]&&j.choices[0].message&&j.choices[0].message.content)||'(empty)';
        this.history.push({role:'assistant',content:txt});
        const md=(window.marked&&marked.parse)||null;
        last.querySelector('.body').innerHTML = md?md(txt):txt.replace(/</g,'&lt;');
        const plan=parsePlan(txt);
        if(plan){ last.querySelector('.body').appendChild(planEl(plan,false)); }
        log.scrollTop=log.scrollHeight;
      }catch(err){
        last.querySelector('.body').innerHTML='<span style="color:var(--red)">⚠ '+err.message+' — OMR :20128 may be offline. Check gateway.</span>';
      }
      send.disabled=false; send.textContent='✈ kirim';
    };
    send.onclick=ask;
    input.addEventListener('keydown',(e)=>{ if(e.key==='Enter'&&!e.shiftKey){ e.preventDefault(); ask(); } });
  }
};

/* ====================================================================
   DASHBOARD CONTROLLER
   ==================================================================== */
const modules=[M1_KPI, M2_PROVIDERS, M3_TOKENS, M4_PIPELINE, M5_CRON, M6_ORG, M7_ACTIVITY, M8_AI];

/* ---------- shadcn-style sidebar nav ---------- */
const NAV=[
  {id:'mod-kpi',ic:'📊',label:'KPI'},
  {id:'mod-providers',ic:'🔌',label:'Providers'},
  {id:'mod-tokens',ic:'🪙',label:'Tokens'},
  {id:'mod-pipeline',ic:'🧩',label:'Pipeline'},
  {id:'mod-cron',ic:'⏰',label:'Cron'},
  {id:'mod-org',ic:'👥',label:'Org'},
  {id:'mod-activity',ic:'📜',label:'Activity'},
  {id:'mod-ai',ic:'🤖',label:'AI Assistant'}
];
function showModule(id){
  document.querySelectorAll('.grid .mod').forEach(n=>{
    n.classList.toggle('hide', n.id!==id);
  });
  document.querySelectorAll('.navitem').forEach(n=>n.classList.toggle('active', n.dataset.id===id));
  window.scrollTo({top:0,behavior:'smooth'});
}
function buildSidebar(){
  const nav=document.getElementById('nav-main');
  NAV.forEach((n,i)=>{
    const a=el('div','navitem'+(i===0?' active':''));
    a.dataset.id=n.id;
    a.innerHTML='<span class="ic">'+n.ic+'</span>'+n.label;
    a.onclick=()=>showModule(n.id);
    nav.appendChild(a);
  });
}
buildSidebar();

/* preserve AI chat history across re-renders: M8 keeps its own state,
   so only re-render M8 if it hasn't been built yet (first paint),
   otherwise skip it (chat input state would be lost). */
let M8_built=false;

async function loadSwarm(){
  // live overlay: board :8081 /api/swarm; also try relative (if served through board)
  const urls=['http://localhost:8081/api/swarm','/api/swarm'];
  const dot=document.getElementById('swarm-dot');
  const status=document.getElementById('swarm-status');
  for(const u of urls){
    try{
      const r=await fetch(u,{cache:'no-store'});
      if(!r.ok) throw new Error('HTTP '+r.status);
      const j=await r.json();
      window.__swarmKpi=j.kpi||{};
      window.__swarmProviders=j.providers||[];
      window.__swarmAgents=j.agents||[];
      window.__swarmStream=j.stream||[];
      window.__swarmActiveTasks=j.active_tasks||[];
      window.__swarmVideo=j.video_render||null;
      if(j.kpi && j.kpi.gateway_live!==undefined){
        dot.className='dot '+(j.kpi.gateway_live?'live':'');
        status.innerHTML='<span class="dot '+(j.kpi.gateway_live?'live':'')+'"></span> /api/swarm: LIVE · gateway '+(j.kpi.gateway_live?'up':'down')+':'+(j.kpi.gateway_port||'—')+' · '+new Date().toLocaleTimeString();
      } else {
        dot.className='dot live'; status.innerHTML='<span class="dot live"></span> /api/swarm: LIVE · '+new Date().toLocaleTimeString();
      }
      return true;
    }catch(_){ /* try next url */ }
  }
  dot.className='dot';
  status.innerHTML='<span class="dot"></span> /api/swarm: OFFLINE — menampilkan data embedded (as of '+DATA.provider_quota.generated_at+')';
  return false;
}

async function renderAll(){
  await loadSwarm();
  modules.forEach(m=>{
    const holder=document.getElementById(m.id);
    if(!holder) return;
    // M8 AI panel: preserve DOM (chat state) across auto-refresh; only clear+render if not built yet
    if(m.id==='mod-ai'){ if(!M8_AI._dom) holder.innerHTML=''; }
    else holder.innerHTML='';
    try{
      m.render(m.data());
    }catch(err){
      holder.appendChild(el('div','warn-box','module '+m.id+' gagal render: '+err.message));
      console.error('[brainstorm-dashboard]', m.id, err);
    }
  });
}

renderAll();
// auto refresh live overlay every 60s
setInterval(renderAll, 60000);
</script>
</body>
</html>
"""


if __name__ == "__main__":
    main()

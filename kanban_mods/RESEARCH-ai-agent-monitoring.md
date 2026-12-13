# Riset: AI Agent Monitoring & Orchestration Dashboard (2026-12-13)

## Konteks
Kita gak punya app publik. Kita punya ekosistem AI agent INTERNAL:
- 8 profil asisten (xendeep, tike, zork, kurasi, etc.)
- 18 cron job
- 10 provider (OMR :20128, OFM :18902, dll)
- Hermes gateway, kanban board :8081, webui :8787

Tujuan: ambil part-part dari referensi, terapkan MODULER (gampang tambah/kurang/edit),
UI diperhatikan (bukan asal tempel), buat dashboard internal.

## 1. HUMAN AgenticTrust (docs.humansecurity.com) [detail penuh dari paste user 2026-12-13]
Akses: Sightline Cyberfraud Defense > Explore > Traffic > AI Agents Monitoring.
Prereq: Sensor >= 10.7.1; MCP visibility butuh Enforcer dgn MCP path variable.

### 1.1 Filters (global)
- Filter ngaruh ke SEMUA panel: Detection Overview + AI Agents List + Agent Details.
- Export: kolom Agent Name + Route bisa ke data export.

### 1.2 Detection Overview (KPI strip, tiap KPI ada delta vs periode sebelumnya)
- Total Volume (Requests)
- Blocked Sessions
- Allowed Sessions
- Monitored Visitors
Delta dihitung vs periode sama panjang sebelum range terpilih (misal last 7 days vs 7 days sebelumnya).

### 1.3 AI Agents List (tabel)
Kolom: Agent Name | Provider | Type (misal Operator / OpenAI / commercial)
  | Trust | Volume (requests) | Visitors (sessions) | Top Targeted Route | Last Seen.
Trust = f(verifikasi agen, spoofability):
  H = fully verified + sulit di-spoof
  M = semi-verified + partially declared
  L = mudah di-spoof
Filter tabel utk cari agent; klik 1 agent -> Agent Details.

### 1.4 Agent Details (per agent, 3 bagian)
(a) Agent summary: name/provider/type + SEMUA permissions; tombol edit -> AI Agents Permissions Management.
(b) Recent Visitors tab:
  - Visitors Over Time: monitored visitors, blocked sessions, allowed sessions (masing-masing + delta)
  - Recent Visitors list: App name | Account ID | email (anon = "Anonymous + Internal VID")
    | Activity (aktivitas PALING SENSITIF + di-allow ga) | Outcome (blocked/allowed) | Last Seen
  - Link "All visitors view" -> AI Visitors Overview dashboard
(c) Overall Agent Traffic History tab:
  - Statistik: Total Requests, Blocked, Allowed (+ delta)
  - Graph blocked vs allowed over time; hover = angka presisi; klik legend = toggle series
  - Top 10 Targeted Routes: route = grup path mirip (ID diganti :id, misal /products/:id);
    hover = copy ke clipboard.

### 1.5 Pola tujuan keseluruhan
identify -> evaluate (trust) -> control (permission block/allow) -> audit (visitors/routes).

## 2. weellio/gander (13 stars, JS, zero-dep Node, MIT, aktif 2 hari lalu)
- Control room utk Claude Code agents
- Live "office floor" (pixel-art geese per session, state: typing/thinking/error/done)
- Needs-you rail (siapa nunggu input / error / diam)
- Danger guard (tahan destructive command, allow/deny)
- Cost per session/project, $/min runaway alert, budget
- Task queue, coordination board (agent post notes/findings utk satu sama lain)
- MCP connector (/mcp), phone console (/phone), Telegram/Slack alerts
- Session replay, agent scorecards, GPU panel, fleet view
- Arsitektur: hook-based (Claude Code hooks -> bridge -> dashboard), zero-dep, local
- Relevaransi ke kita: PATTERN (bukan tool)-nya: hook -> bridge -> dashboard, modular, local

## 3. youware-labs/pai-agent-sdk (26 stars, Python, Pydantic AI)
- Framework bikin AI agent (bukan dashboard, tapi pola moduler)
- Hierarchical agents (subagent delegation, tool inheritance)
- Skills system (markdown, hot reload, progressive loading)
- Human-in-the-loop (approval utk sensitive ops)
- Toolset architecture (pre/post hooks: logging, validation, error)
- Resumable sessions (export/restore AgentContext)
- Relevaransi ke kita: pola skills/hierarchical agents HARMONIS dgn cara kita kerja
  (8 profil = agents, skills kita = skills system, Xendeep orkestrasi = hierarchical)

## 5. paperclipai/paperclip (121k*, TS/Node+React, MIT, pnpm monorepo, aktif)
"Open-source app everyone uses to manage agents at work."
Node.js server + React UI utk orchestrasi tim AI agent. "If OpenClaw is an employee, Paperclip is the company."
Support: OpenClaw, Claude Code, Codex, Cursor, Gemini CLI, OpenCode, Pi, Hermes+Gateway, Grok, Kimi.

### 4 Pilar
- Agentic Task Manager: task + approval/review gates + auditable routines
- Org Chart for Agents: mixed human+agent hierarchy, roles, permissions, delegation
- Agent Employee Training: Skill Studio, evals, perf reviews, skill version history
- Agentic OS: cross-provider runtime, sandboxing, SSO/GRC/RBAC, cost control, data privacy

### Yang penting buat kita
- Heartbeat Execution: DB-backed wakeup queue + coalescing + budget check + secret
  injection + skill loading + adapter invocation. "If it can receive a heartbeat, it's hired."
- Budget & Cost: tracking per company/agent/project/goal/issue/provider/model;
  warning threshold + hard stop
- Routines & Schedules: cron/webhook/API trigger -> creates tracked issue + wakes agent
- Atomic task checkout: 1 assignee + execution lock; blocker dependencies
- Portable company templates: export/import org+agents+skills (secret scrubbed)
- Org boundaries: company-scoped access checks

### Design Principles (DESIGN.md)
1. One way to say each thing: 1 Button, 1 Card, 1 Table. Variants are props, not new components.
2. Token layer = single source (ui/src/index.css, Tailwind v4). No hex, no raw px, no arbitrary.
3. Spacing routes via tokens; vertical rhythm uses 1 gap, not per-element margins.
4. Hierarchy by position/size/weight, not borders/dividers/backgrounds.
5. Status is systematic: running/paused/blocked/awaiting-approval/over-budget = 1 token set,
   used identically everywhere (badge, row, chart, log).
6. Machine values (IDs, costs, token counts, timestamps) use monospace + consistent formatting.
7. 1 name per concept; buttons name actions; empty state says what to do first.
8. Agent-modifiable: change = "edit tokens + run checks", not "visit 40 files".
9. Links for destinations, buttons for actions.

## Insight tambahan
Paperclip = kontrol plane utk tim AI agent. Kita punya mini version: 8 profil + 18 cron
+ 10 provider + Hermes. Yang bisa di-adopsi moduler:
- Task thread + approval gate (pipeline kerjaan, verifikasi, approve)
- Org chart (visualisasi profil asisten + Xendeep)
- Heartbeat queue (cron + delegate task)
- Budget/cost (OMR + quota_router)
- Design principle (acuan buat dashboard :8081: KPI-atas + status token + 1 name per concept)

## 4. yang gak bisa diambil (Cloudflare)
- Choreolabs agent-manager
- Youware "build AI agent dashboard in 30 min" guide
- Google search results (belum dijalankan)

## Insight: pola yang bisa di-adopsi ke ekosistem kita
1. MODULER: tiap panel = modul (KPI, agent list, trust, activity, routes, cost, queue)
   -> gampang tambah/kurang/edit tanpa ngutak-atik yg lain
2. DATA-driven: bridge/API tunggal (seperti /api/swarm yg udah) -> semua panel baca dari situ
3. HOOK-based: agen (profil/cron) -> kirim event ke bridge -> dashboard render
   (seperti Gander: hooks -> bridge -> dashboard)
4. TRUST/STATE per agen: H/M/L, status (working/waiting/error/done)
5. UI: KPI strip atas + panel grid (ala HUMAN + Swarm panel kita)
   -> acuan desain DASHBOARD-DESIGN-REF.md (KPI-atas ringkas)
6. ORG CHART + TASK THREAD + APPROVAL GATE (Paperclip): visualisasi 8 profil
   sebagai "org" + pipeline kerjaan dgn verifikasi
7. DESIGN TOKEN (Paperclip DESIGN.md): 1 token source, status token konsisten,
   hierarchy by position/weight, machine values monospace

## Rekomendasi langkah
- Gw belum mulai bikin. Tunggu user arah: mau modul apa dulu, scope mana.
- Kandidat modul (ambil dari 3 referensi):
  (a) KPI strip + Agent list (HUMAN)
  (b) Needs-you rail + trust badge (Gander)
  (c) Coordination board / activity log (Gander)
  (d) Cost/quota per provider (Gander + OMR)
  (e) Hierarchical view profil -> subagents (pai-sdk)

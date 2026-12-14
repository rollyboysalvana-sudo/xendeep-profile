# RESEARCH: AgentRails (rforgeon/AgentRails)
**Date:** 2026-12-14
**URL:** https://github.com/rforgeon/AgentRails
**Repo size:** 698B (clone /tmp/AgentRails, depth=1)
**Stars:** ~20 (per clone; verify later)

## TL;DR
Next.js 15 + Tailwind CSS + shadcn/ui (Radix + cva + lucide-react).
Dashboard khusus **n8n agents**: monitor workflows + executions,
"Cursor for agents" (AI chat assistant yang generate workflow JSON).

## Struktur
```
src/
├── app/
│   ├── api/
│   │   ├── anthropic/          # proxy Anthropic (chat)
│   │   └── n8n/
│   │       ├── [...path]       # generic proxy
│   │       ├── executions/     # GET executions
│   │       │   └── [id]
│   │       └── workflows/      # GET/POST
│   │           └── [id]/       # GET, activate, deactivate
│   └── dashboard/
│       ├── _components/
│       │   ├── agent-chat.tsx      # AI chat assistant
│       │   └── require-api-config.tsx
│       ├── chat/_components/
│       ├── settings/
│       └── workflows/
│           ├── [id]/_components/
│           └── _components/workflow-stats.tsx
├── components/
│   ├── app-sidebar.tsx         # shadcn Sidebar + nav
│   ├── nav-main.tsx
│   ├── nav-projects.tsx
│   ├── nav-user.tsx
│   ├── team-switcher.tsx
│   └── ui/                     # shadcn primitives
│       ├── avatar.tsx, breadcrumb.tsx, button.tsx, card.tsx,
│       ├── collapsible.tsx, dialog.tsx, dropdown-menu.tsx,
│       ├── form.tsx, input.tsx, label.tsx, separator.tsx,
│       ├── sheet.tsx, sidebar.tsx, skeleton.tsx, table.tsx,
│       ├── tabs.tsx, tooltip.tsx
├── hooks/use-mobile.tsx
└── lib/
    ├── api/
    │   ├── n8n-provider.tsx    # React context (client + anthropicKey)
    │   └── n8n.ts              # n8n client wrapper
    └── utils.ts
```

## Deps (package.json)
- next 15.1.6, react 19, react-dom 19
- @anthropic-ai/sdk ^0.36.3
- Radix: avatar, collapsible, dialog, dropdown-menu, label, separator, slot, tabs, tooltip
- class-variance-authority ^0.7.1
- clsx ^2.1.1
- lucide-react ^0.474.0
- next-themes (theme toggle)
- react-hook-form + zod + @hookform/resolvers
- tailwindcss + postcss
- (no chart lib — pakai Card + text saja, belum ada recharts/chart.js)

## Pattern Penting
1. **`useN8n()` context** — `lib/api/n8n-provider.tsx`:
   - singleton client
   - anthropicKey + n8nUrl dari localStorage
   - `client.getWorkflows()` / `getExecutions()`
2. **KPI 5-grid** — `workflow-stats.tsx`:
   ```tsx
   <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-5">
     <Card className="p-4">
       <h3 className="text-sm font-medium text-muted-foreground">Label</h3>
       <div className="text-2xl font-bold [value]">
       <div className="text-sm text-muted-foreground mt-1">[sub]</div>
     </Card>
     ... 5x
   </div>
   ```
   - Warna per KPI: green (success), red (failed), blue (time), default
3. **Status badge** — inline-block rounded-full + conditional class
   - success=green, failed=red
4. **AI Chat (MASTER_PROMPT)** — `agent-chat.tsx`:
   - long system prompt + lucide icons
   - Anthropic Messages API via `/api/anthropic` proxy
   - Suggest workflow updates with JSON in code blocks
   - "suggestedUpdate" card dengan preview + apply
5. **shadcn Sidebar** — `app-sidebar.tsx`:
   - shadcn Sidebar component (Collapsible, Group, Item, Rail, Trigger)
   - navMain + navProjects + teams switcher
6. **API proxy** — Next.js route handlers:
   - `/api/n8n/[...path]` generic (n8n REST)
   - `/api/anthropic` specific
   - CORS-safe (next server-side)

## Desain
- Tailwind theme via CSS vars (`--background`, `--foreground`, `--card`, `--muted-foreground`, `--primary`, `--radius`)
- shadcn dark/light theme toggle
- Density: KPI strip 5-grid, table di bawah, sidebar kiri
- 1 nama per konsep (shadcn convention)
- Status badge konsisten: success=green, failed=red, running=blue

## Apa yang BISA kita pinjam (mapping ke ekosistem xEndEep)
| AgentRails | xEndEep |
|------------|---------|
| `useN8n()` client context | `useSwarm()` context (fetch /api/swarm) |
| `workflow-stats.tsx` 5-KPI | M1 KPI strip (providers, calls, tokens, cron, gateway) |
| Status badge | M2 Provider list (trust H/M/L, status healthy/degraded/exhausted) |
| AI chat (MASTER_PROMPT) | Brainstorm assistant (generate IDE-PLAN card dari natural language) |
| shadcn Sidebar | M6 Org chart (8 profil + Xendeep manager) |
| `/api/[...path]` proxy | `/api/swarm` (board :8081) — udah ada |
| workflow-stats success/failed | M5 Cron (active/paused + last_status) |
| avgExecutionTime | M2 latency_ms per provider/model |
| lastExecution | M7 Activity log (stream[]) |

## Gap (yang gak ada di AgentRails)
- **GAK ADA chart** (recharts/chart.js) — kita punya M3 bar chart tokens
- **GAK ADA token breakdown per model** — ini fitur kita, mereka n8n
- **GAK ADA exhaustion predictor** — fitur kita (quota_router)
- **GAK ADA cron jobs monitoring** — fitur kita (18 jobs)
- **GAK ADA modular {id,data(),render()} pattern** — mereka React (hook-based)
- n8n-specific — kita pake data Hermes/OmniRoute

## Rekomendasi
**BOleh DIPAKAI** sebagai **DESIGN REFERENCE + PATTERNS**, tapi:
1. **Tech stack beda**: mereka Next.js 15, kita single-file HTML+JS.
   - Opsi A: rebuild `brainstorm_dashboard.html` pake Next.js (berat, build step, pnpm install)
   - Opsi B: **adaptasi pattern-nya** ke single-file HTML (shadcn style, KPI 5-grid, sidebar, status badge, AI chat panel)
   - Opsi C: bikin **hybrid** — HTML main (single-file) + AI chat panel pakai iframe Next.js

**REKOMENDASI: Opsi B** (adaptasi pattern, gak rebuild).
Alasan:
- Gak perlu install pnpm/next
- Single-file masih portable (bisa di-host di :8090)
- Semua pattern udah di-dokumentasi di RESEARCH file ini
- AI chat panel (AgentChat) = fitur baru yang powerful: user tanya "tambahin cron buat monitor X" → AI generate card IDE-PLAN + auto-add ke pipeline
- Modular structure {id,data(),render()} tetap dipakai

## File Reference
- `/tmp/AgentRails/` (clone, depth=1)
- `/tmp/AgentRails/src/app/dashboard/_components/agent-chat.tsx` — AI chat pattern
- `/tmp/AgentRails/src/app/dashboard/workflows/_components/workflow-stats.tsx` — KPI 5-grid
- `/tmp/AgentRails/src/components/app-sidebar.tsx` — shadcn Sidebar
- `/tmp/AgentRails/src/lib/api/n8n-provider.tsx` — context pattern

## Tim Dev Brief
Dispatch ke: **Rezer** (one-shot builder)
Tugas: upgrade `brainstorm_dashboard.html` (single-file) dengan 4 enhancement dari AgentRails:
1. **KPI 5-grid** (shadcn style, warna per KPI) — replace M1
2. **Status badge konsisten** (success=green, failed=red, running=blue, awaiting=orange) — apply ke M2/M5/M7
3. **Sidebar shadcn-style** (navMain 7 modul + teams switcher) — replace top nav
4. **AI Brainstorm Assistant panel** (MASTER_PROMPT + Anthropic proxy) — panel baru M8
   - Input: natural language
   - Output: suggested IDE-PLAN card (title, description, impact, effort) + auto-add
   - Pakai OMR :20128 (model default agnes/agnes-3.0-flash)

**Token budget**: ~300k tokens (reaksinya gede karena file HTML 94KB + 4 enhancement)

**Acceptance**:
- `brainstorm_dashboard.html` updated
- 7 modul tetap (M1-M7) + M8 AI assistant
- KPI strip 5-grid, sidebar kiri, status badge konsisten
- AI panel: user input → JSON card → "Apply to IDE-PLAN" button
- `python3 gen_brainstorm_dashboard.py` re-generate OK
- `node --check` embedded JS OK
- Commit + push ke GitHub
